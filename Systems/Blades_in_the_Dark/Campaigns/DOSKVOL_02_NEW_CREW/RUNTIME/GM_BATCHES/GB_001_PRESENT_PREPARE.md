# GM Batch Manifest｜Greybar Opening Presentation

~~~yaml
manifest_id: GB-001-PRESENT-PREPARE
batch_id: BATCH_GB_001_PRESENT
event_id: EVT_GB_001_OPENING
event_revision_id: EVT_GB_001_OPENING_R2_PRESENTED
revision_of: EVT_GB_001_OPENING_R1
campaign_id: bitd_doskvol_02_new_crew
run_id: RUN_GB_001
session_id: SESSION_001
base_revision: GB-R1-INITIAL
target_revision: GB-R2-OPENING
repository_base_commit: 2d6641c7c73a96c80d32b5cea5b20b4c48f09939
visibility: PLAYER_VISIBLE
recipient_scope: PLAYER_PC_ZANGFA
payload_fingerprint: NOT_AVAILABLE
status: PREPARED
previous_published_checkpoint_ref: "GB-R1-INITIAL"
projection_targets:
  - target: CAMPAIGN_STATE
    record_ref: Systems/Blades_in_the_Dark/Campaigns/DOSKVOL_02_NEW_CREW/CAMPAIGN_STATE.md#6.1
    status: PENDING
  - target: CHARACTER_STATE
    record_ref: Systems/Blades_in_the_Dark/Campaigns/DOSKVOL_02_NEW_CREW/CHARACTER_STATE.md
    status: PENDING
  - target: SESSION_LOG
    record_ref: Systems/Blades_in_the_Dark/Campaigns/DOSKVOL_02_NEW_CREW/SESSION_LOGS/SESSION_001.md#EVT_GB_001_OPENING
    status: PENDING
reconciliation:
  checked_event_ids: []
  unresolved_targets: []
  mismatch_reasons: []
notes:
  - The opening scene was actually presented to the player in the current conversation.
  - No player action has yet been declared or resolved.
  - This event establishes the lair opening scene only; no Score, clock, commission, or NPC opportunity was initiated.
~~~

This PREPARE record is immutable. Publication proof will be a new manifest revision.
