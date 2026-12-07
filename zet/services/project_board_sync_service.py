"""Issue-driven project updates, with a read-only preview and rerunnable writes."""
from urllib.parse import quote

from zet.services.github_client import TaskServiceError
from zet.services.issue_workflow_labels import ATTENTION_LABELS, MANUAL_STAGES, STARTED_LABELS, WORKFLOW_LABELS


FIELD_FRAGMENT = """
... on ProjectV2Field { id name }
... on ProjectV2SingleSelectField { id name options { id name } }
"""
ITEM_FRAGMENT = """
id isArchived updatedAt
content { ... on Issue { id number repository { nameWithOwner } } }
"""


def desired_fields(issue, values, names, *, reopening=False, removed_attention=False):
    """Return only governed field values; leave manual queue planning intact."""
    if issue["state"] == "closed":
        return {"Status": "Done", "Horizon": "Done", "Attention": "None"}
    if reopening:
        result = {"Status": "Todo", "Attention": "None"}
        if values.get("Horizon") in {None, "Done"}:
            result["Horizon"] = "Next"
        return result
    result = {}
    manual = values.get("Status") in MANUAL_STAGES
    if names & STARTED_LABELS:
        result.update(Status=values["Status"] if manual else "In Progress", Horizon="Now")
        result["Attention"] = "Needs Joe" if names & ATTENTION_LABELS else (
            "Blocked" if values.get("Attention") == "Blocked" else "None")
    elif "codex-ready" in names and not values.get("Status"):
        result["Status"] = "Todo"
    if manual:
        result["Horizon"] = "Now"
    if removed_attention and not names & ATTENTION_LABELS and values.get("Attention") == "Needs Joe":
        result["Attention"] = "None"
    return result


class ProjectBoardSyncService:
    def __init__(self, github, project_github=None, *, owner="Joebok", number=1):
        self.github = github
        self.project_github = project_github or github
        self.owner, self.number = owner, number
        self.project_id = None
        self.fields = {}

    def _connection(self, query, path, **variables):
        cursor = None
        while True:
            data = self.project_github.graphql(query, cursor=cursor, **variables)
            for part in path:
                if not isinstance(data, dict) or data.get(part) is None:
                    raise TaskServiceError("The configured project or item is unavailable.")
                data = data[part]
            yield from data["nodes"]
            if not data["pageInfo"]["hasNextPage"]:
                break
            following = data["pageInfo"]["endCursor"]
            if not following or following == cursor:
                raise TaskServiceError("GitHub project pagination did not advance.")
            cursor = following

    def discover(self):
        data = self.project_github.graphql("""
            query($owner:String!, $number:Int!) {
              user(login:$owner) { projectV2(number:$number) { id } }
            }""", owner=self.owner, number=self.number)
        project = (data.get("user") or {}).get("projectV2")
        if not project:
            raise TaskServiceError("The configured personal project is unavailable.")
        self.project_id = project["id"]
        query = """query($id:ID!, $cursor:String) {
          node(id:$id) { ... on ProjectV2 { fields(first:100, after:$cursor) {
            nodes { """ + FIELD_FRAGMENT + """ } pageInfo { hasNextPage endCursor }
          } } }
        }"""
        self.fields = {field["name"]: field for field in self._connection(query, ["node", "fields"], id=self.project_id)}
        for name, options in {"Status": {"Todo", "In Progress", "Done", *MANUAL_STAGES},
                              "Horizon": {"Now", "Next", "Done"},
                              "Attention": {"None", "Needs Joe", "Blocked"}}.items():
            field = self.fields.get(name, {})
            if not options <= {option["name"] for option in field.get("options", [])}:
                raise TaskServiceError(f"Project field {name} is missing required options; no writes were attempted.")

    def items(self, *, include_archived=False):
        query = """query($id:ID!, $cursor:String) {
          node(id:$id) { ... on ProjectV2 { items(first:100, after:$cursor) {
            nodes { """ + ITEM_FRAGMENT + """ } pageInfo { hasNextPage endCursor }
          } } }
        }"""
        return [item for item in self._connection(query, ["node", "items"], id=self.project_id)
                if (include_archived or not item["isArchived"])
                and (item.get("content") or {}).get("repository", {}).get("nameWithOwner") == self.github.repository]

    def values(self, item_id):
        query = """query($id:ID!, $cursor:String) {
          node(id:$id) { ... on ProjectV2Item { fieldValues(first:100, after:$cursor) {
            nodes { ... on ProjectV2ItemFieldSingleSelectValue {
              name field { ... on ProjectV2SingleSelectField { name } }
            } } pageInfo { hasNextPage endCursor }
          } } }
        }"""
        return {value["field"]["name"]: value["name"]
                for value in self._connection(query, ["node", "fieldValues"], id=item_id) if value.get("field")}

    def inventory(self):
        """Bounded repair scope: current project issues plus labeled repository issues."""
        items = {item["content"]["number"]: item for item in self.items(include_archived=True)}
        archived = {number for number, item in items.items() if item["isArchived"]}
        numbers = set(items) - archived
        for issue in self.github.issues(state="all"):
            if {label["name"] for label in issue["labels"]} & WORKFLOW_LABELS:
                # Archived project items are deliberately excluded from a repair.
                if issue["number"] not in archived:
                    numbers.add(issue["number"])
        return numbers, items

    def _reopening(self, issue, item, values, names):
        """Use current timeline, not an old webhook, to fence reopen cleanup."""
        events = self.github.repo_api(f"/issues/{issue['number']}/timeline?per_page=100", paginate=True)
        last_reopen = -1
        labeled = {}
        last_attention_removal = -1
        for index, event in enumerate(events):
            kind, name = event.get("event"), (event.get("label") or {}).get("name")
            if kind == "reopened":
                last_reopen = index
            if kind == "labeled":
                labeled[name] = index
            if kind == "unlabeled" and name in ATTENTION_LABELS:
                last_attention_removal = index
        stale = set()
        if last_reopen >= 0:
            stale = {name for name in names & WORKFLOW_LABELS if name in labeled and labeled[name] < last_reopen}
        effective = names - stale
        reset = False
        if last_reopen >= 0 and not effective & WORKFLOW_LABELS:
            reopened_at = events[last_reopen]["created_at"]
            reset = values.get("Status") == "Done" or values.get("Horizon") == "Done" or (
                item is not None and item["updatedAt"] <= reopened_at)
        removed = last_attention_removal > max((labeled.get(name, -1) for name in ATTENTION_LABELS), default=-1)
        if removed and item and item["updatedAt"] > events[last_attention_removal]["created_at"]:
            # Later manual attention must survive unrelated events and repairs.
            removed = False
        return effective, stale, reset, removed

    def preview(self, number, item=None):
        issue = self.github.repo_api(f"/issues/{number}")
        if "pull_request" in issue:
            raise TaskServiceError("Project synchronization accepts issues, not pull requests.", 422)
        names = {label["name"] for label in issue["labels"]}
        values = self.values(item["id"]) if item else {}
        cleanup, reset, removed = set(), False, False
        effective = names
        if issue["state"] == "closed":
            cleanup = names & WORKFLOW_LABELS
        else:
            effective, cleanup, reset, removed = self._reopening(issue, item, values, names)
        desired = desired_fields(issue, values, effective, reopening=reset, removed_attention=removed)
        return {"number": number, "item_id": item["id"] if item else None,
                "add_item": item is None and bool(names & WORKFLOW_LABELS),
                "before": values, "changes": {key: value for key, value in desired.items() if values.get(key) != value},
                "remove_labels": sorted(cleanup), "issue_updated_at": issue["updated_at"],
                "labels": sorted(names), "state": issue["state"], "node_id": issue["node_id"]}

    def _set_field(self, item_id, name, value):
        field = self.fields[name]
        option = next(option["id"] for option in field["options"] if option["name"] == value)
        try:
            self.project_github.graphql("""
              mutation($project:ID!, $item:ID!, $field:ID!, $option:String!) {
                updateProjectV2ItemFieldValue(input:{projectId:$project, itemId:$item,
                  fieldId:$field, value:{singleSelectOptionId:$option}}) { projectV2Item { id } }
              }""", project=self.project_id, item=item_id, field=field["id"], option=option)
        except TaskServiceError as exc:
            raise TaskServiceError(f"Project field {name} -> {value} failed: {exc}") from exc

    def sync(self, number, *, apply=False):
        if not self.project_id:
            self.discover()
        matches = [item for item in self.items(include_archived=True) if item["content"]["number"] == number]
        item = matches[0] if matches else None
        if item and item["isArchived"]:
            return {"number": number, "skipped": "Archived project item."}
        result = self.preview(number, item)
        if not apply:
            return result
        if not item and not result["add_item"]:
            return dict(result, skipped="Issue is not tracked by this project or workflow.")
        # Refresh both the issue and project item immediately before writing.
        latest = self.preview(number, item)
        if latest != result:
            raise TaskServiceError(f"Issue #{number} changed during preview; rerun synchronization.", 409)
        item_id = result["item_id"]
        if not item_id:
            data = self.project_github.graphql("""
              mutation($project:ID!, $issue:ID!) {
                addProjectV2ItemById(input:{projectId:$project, contentId:$issue}) { item { id } }
              }""", project=self.project_id, issue=result["node_id"])
            item_id = data["addProjectV2ItemById"]["item"]["id"]
        for name, value in result["changes"].items():
            if name == "Status" and value == "In Progress":
                current = self.values(item_id).get("Status")
                if current in MANUAL_STAGES:
                    value = current
                    result["changes"][name] = current
            self._set_field(item_id, name, value)
        saved = self.values(item_id)
        if any(saved.get(name) != value for name, value in result["changes"].items()):
            raise TaskServiceError(f"Issue #{number}: project fields did not retain the requested values. Rerun repair.")
        issue = self.github.repo_api(f"/issues/{number}")
        # Adding project membership or native status sync can update updated_at.
        # Fence the actual rule inputs, not timestamps changed by our own writes.
        if (issue["state"] != result["state"]
                or sorted(label["name"] for label in issue["labels"]) != result["labels"]):
            raise TaskServiceError(f"Issue #{number} changed during project writes. Rerun repair.", 409)
        for name in result["remove_labels"]:
            self.github.repo_api(f"/issues/{number}/labels/{quote(name, safe='')}", method="DELETE")
        final = self.github.repo_api(f"/issues/{number}")
        if final["state"] != result["state"] or {label["name"] for label in final["labels"]} & set(result["remove_labels"]):
            raise TaskServiceError(f"Issue #{number}: workflow-label cleanup did not persist. Rerun repair.")
        return dict(result, item_id=item_id, verified=saved, applied=True)
