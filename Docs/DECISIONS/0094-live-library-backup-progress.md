# 0094 - Live library backup progress

Status: accepted for follow-up work on issue #300.

The backup copies eligible files as discovery finds them. Each successful copy
is recorded in an append-only progress file. Previously published files remain
available through the prior manifest during a rerun. The completed
manifest is published atomically. File and source record errors are reported
without discarding independently captured files. A partial manifest is usable
for file recovery.

An interrupted first run can leave a progress file without a final manifest.
Files-only restore reads those verified blob references. The normal restore
continues to validate and project workspace records before publishing a library.
This supersedes ADR 0093's requirement that every source be unchanged before
publishing a manifest. The selected image and authored file scope remains the
same. A later capture can include work published while the earlier run was active.

The backup service retries Windows sharing violations on destination operations
for a short bounded interval. It keeps the existing Dropbox staging location and
records whether a failure occurred before or after blob bytes were saved.
