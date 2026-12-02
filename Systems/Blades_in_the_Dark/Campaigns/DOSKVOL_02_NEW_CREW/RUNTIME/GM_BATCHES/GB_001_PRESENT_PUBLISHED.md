# GM Batch Reconciliation｜Greybar Opening Presentation

~~~yaml
manifest_id: GB-001-PRESENT-PUBLISHED
supersedes_ref: RUNTIME/GM_BATCHES/GB_001_PRESENT_PREPARE.md
batch_id: BATCH_GB_001_PRESENT
event_id: EVT_GB_001_OPENING
event_revision_id: EVT_GB_001_OPENING_R2_PRESENTED
revision_of: EVT_GB_001_OPENING_R1
campaign_id: bitd_doskvol_02_new_crew
run_id: RUN_GB_001
session_id: SESSION_001
base_revision: GB-R1-INITIAL
target_revision: GB-R2-OPENING
visibility: PLAYER_VISIBLE
recipient_scope: PLAYER_PC_ZANGFA
payload_fingerprint: NOT_AVAILABLE
status: PUBLISHED
previous_published_checkpoint_ref: "GB-R1-INITIAL / GB_001_INITIAL_PUBLISHED.md"
projection_targets:
  - target: CAMPAIGN_STATE
    record_ref: Systems/Blades_in_the_Dark/Campaigns/DOSKVOL_02_NEW_CREW/CAMPAIGN_STATE.md#6.1
    applied_commit: eeb237127c080887b2167ce93fafaa84146e9e20
    content_sha: 0cdaedd1333453088a3b2be5f8906f78d6763f47
    independent_readback: VERIFIED
  - target: CHARACTER_STATE
    record_ref: Systems/Blades_in_the_Dark/Campaigns/DOSKVOL_02_NEW_CREW/CHARACTER_STATE.md
    applied_commit: bad1744a80331b96aac9ad0e5115bfd4e00fd848
    content_sha: 2da02dd8c391a5b7aedb459567f472fe2ebafbee
    independent_readback: VERIFIED
  - target: SESSION_LOG
    record_ref: Systems/Blades_in_the_Dark/Campaigns/DOSKVOL_02_NEW_CREW/SESSION_LOGS/SESSION_001.md#EVT_GB_001_OPENING
    applied_commit: e8c4f36d87707f672249929eafc442a60aad6639
    content_sha: ce446646cf85d2dcb3aa29a11d2eb7e9d0572753
    independent_readback: VERIFIED
reconciliation:
  checked_event_ids:
    - EVT_GB_001_OPENING
  unresolved_targets: []
  mismatch_reasons: []
  verified_fields:
    - runtime.phase
    - runtime.current_scene_id
    - runtime.scene_status
    - runtime.entry_presented
    - runtime.game_time
    - runtime.location
    - runtime.present_characters
    - resume.can_advance
    - character.current_time_and_location
    - session_log.presentation_status
    - session_log.runtime_application
~~~

All three required targets were independently read back from main and matched the event/batch identity and expected contents. The opening event is published and the active Free Play checkpoint is ready for player action.
