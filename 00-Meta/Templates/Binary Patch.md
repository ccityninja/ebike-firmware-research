---
tags: [template, patch, binary, modification]
target_firmware: ""
patch_type: "speed|throttle|bms|custom"
date_created: "{{date}}"
status: "draft"
---

# Binary Patch: {{target_firmware}} - {{patch_type}}

**Target Firmware:** {{target_firmware}}
**Patch Type:** {{patch_type}}
**Status:** {{status}}
**Date:** {{date}}

## Patch Details

| Address | Original Bytes | Patched Bytes | Instruction Change | Description |
|---------|----------------|---------------|-------------------|-------------|

## Verification

- [ ] Static analysis confirms change
- [ ] Dynamic testing on bench
- [ ] Field testing completed
- [ ] Rollback procedure documented

## Reversibility

**Rollback Method:**
**Backup Location:**

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|

## Related Notes

- [[Analysis/Notes/{{target_firmware}}]]
- [[Firmware/Images/{{target_firmware}}]]

## Tags

#patch #{{patch_type}} #{{target_firmware}}