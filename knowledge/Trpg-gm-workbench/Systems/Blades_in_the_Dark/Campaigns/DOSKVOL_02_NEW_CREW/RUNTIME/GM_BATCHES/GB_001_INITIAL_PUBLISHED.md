# GM Batch Reconciliation｜Greybar Opening Initial Checkpoint

~~~yaml
manifest_id: GB-001-INITIAL-PUBLISHED
supersedes_ref: RUNTIME/GM_BATCHES/GB_001_INITIAL_PREPARE.md
batch_id: BATCH_GB_001_INITIAL
event_id: EVT_GB_001_OPENING
event_revision_id: EVT_GB_001_OPENING_R1
campaign_id: bitd_doskvol_02_new_crew
run_id: RUN_GB_001
session_id: SESSION_001
base_revision: NOT_APPLICABLE
target_revision: GB-R1-INITIAL
published_runtime_commit: 9185b5dbfbe76551b6b52afea9420a14e7ab72f7
visibility: GM_ONLY
recipient_scope: NOT_APPLICABLE
payload_fingerprint: NOT_AVAILABLE
status: PUBLISHED
projection_targets:
  - target: CAMPAIGN_STATE
    record_ref: Systems/Blades_in_the_Dark/Campaigns/DOSKVOL_02_NEW_CREW/CAMPAIGN_STATE.md#6.1
    applied_commit: 9185b5dbfbe76551b6b52afea9420a14e7ab72f7
    independent_readback: VERIFIED
    verified_fields:
      - runtime.phase
      - runtime.current_scene_id
      - runtime.scene_status
      - runtime.entry_presented
      - runtime.game_time
      - runtime.location
      - resume.opening_event_id
      - resume.opening_authorization_ref
      - persistence.batch_id
reconciliation:
  checked_event_ids:
    - EVT_GB_001_OPENING
  unresolved_targets: []
  mismatch_reasons: []
~~~

The initial checkpoint was independently read back from the published main branch and matched the prepared opening baseline. The opening scene remains NOT_ENTERED until its player-visible presentation is delivered.
