# Downtime render limits

## Goal

Keep routine candidate boards moving during downtime while limiting how much final image work is staged. Let Joe edit the time limits on the Config page and in the config file.

## In scope

- Add Morning, default 5:00am, and Bedtime, default 9:00pm, to the config file and Config page.
- Add Final Render Runtime, default 6 minutes, and Waking Max Downtime, default 1 hour, to both configuration surfaces.
- During bedtime hours, calculate a final image render allowance using the applicable overnight interval and Final Render Runtime. Handle dates correctly across midnight.
- During waking hours, calculate an allowance using Waking Max Downtime and Final Render Runtime.
- Stage the empty candidate slots that fit. Keep Downtime Render enabled for a board with remaining unstaged slots; use the current completion behavior when all slots are queued.
- Always stage eligible MP4 exports without charging them against the final image allowance.
- Inspect recent final render timings read-only and recommend a reasonable initial runtime estimate.
- Produce Luna sized implementation packets with affected files, dependencies, acceptance checks, and validation after inspecting the current implementation.

## Open questions

- Should an overnight downtime use only the time remaining until the next Morning, or the entire Bedtime-to-Morning interval? For example, at 3:00am the defaults allow 20 renders using remaining time or 80 using the full overnight interval.
- Check how current downtime events and outstanding work affect budget reuse before proposing the detailed staging contract.

## Constraints

- Planning and read-only investigation only. Implementation requires a later explicit request.
- Preserve current queue ownership, universe isolation, attempt fencing, and board eligibility rules.
- Use existing approved tests and disposable checks. Adding permanent tests requires Joe's explicit approval.
- Keep unrelated existing working tree edits intact. Use one agent.

## Research to complete

- Trace downtime staging, pipeline completion flags, MP4 handling, and configuration persistence/UI.
- Find recent final image execution timings and distinguish execution time from queue waiting time.
- Map acceptance checks to the approved E2E scenarios and identify any disposable validation needed.
