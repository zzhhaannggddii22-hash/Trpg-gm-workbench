# GM Batch Manifest｜Greybar Opening Initial Checkpoint

~~~yaml
manifest_id: GB-001-INITIAL-PREPARE
batch_id: BATCH_GB_001_INITIAL
event_id: EVT_GB_001_OPENING
event_revision_id: EVT_GB_001_OPENING_R1
campaign_id: bitd_doskvol_02_new_crew
run_id: RUN_GB_001
session_id: SESSION_001
base_revision: NOT_APPLICABLE
target_revision: GB-R1-INITIAL
repository_base_commit: d4cb5a7f5d13d72cbb5cac9f6109f2814b34e0dc
visibility: GM_ONLY
recipient_scope: NOT_APPLICABLE
payload_fingerprint: NOT_AVAILABLE
status: PREPARED
previous_published_checkpoint_ref: NOT_APPLICABLE
projection_targets:
  - target: CAMPAIGN_STATE
    record_ref: Systems/Blades_in_the_Dark/Campaigns/DOSKVOL_02_NEW_CREW/CAMPAIGN_STATE.md#6.1
    status: PENDING
reconciliation:
  checked_event_ids: []
  unresolved_targets: []
  mismatch_reasons: []
notes:
  - Initial checkpoint only; scene is NOT_ENTERED and has not yet been presented.
  - Player's explicit start authorization is this conversation's message: "开始游戏吧".
  - No Score, clock, commission, or NPC opportunity is started by this checkpoint.
~~~

This PREPARE record is immutable. Later application/publication proof must be a new manifest revision with supersedes_ref.
