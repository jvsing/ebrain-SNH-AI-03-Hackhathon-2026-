# Streamlit to React parity

Each row links the old check to its React counterpart or explains why the old expectation is specific to Streamlit.
Parameterized tests appear once by test function. The old tests still run against the rollback site.

103 legacy test functions are accounted for.
## `tests/web/test_web_signin.py`

| Streamlit test | React counterpart or reason |
|---|---|
| `test_the_notice_is_shown_before_sign_in_and_nothing_private_is_requested` | `tests/ui/test_react_security.py::test_signed_out_routes_and_notice_never_fetch_private_records` |
| `test_sign_in_outcomes_are_reported` | `tests/ui/test_react_security.py::test_sign_in_uses_fixed_failure_copy` |
| `test_a_refused_session_loses_the_token_and_everything_it_showed` | `tests/ui/test_react_security.py::test_unconfirmed_session_hides_everything_and_retry_recovers`; `tests/test_react_signin.py::test_live_refusals_destroy_cookie_sessions` |
| `test_an_unconfirmed_session_shows_nothing_but_retry` | `tests/ui/test_react_security.py::test_unconfirmed_session_hides_everything_and_retry_recovers` |
| `test_the_session_is_checked_again_on_every_run` | `tests/test_react_signin.py::test_parallel_cookie_requests_refresh_once_and_check_each_principal_live` |
| `test_sign_out_ends_the_session_at_the_auth_server_and_clears_the_page` | `tests/ui/test_react_security.py::test_signout_clears_private_routes_back_and_other_tabs` |
| `test_an_unconfirmed_sign_out_is_said_so` | `tests/ui/test_react_security.py::test_signout_clears_private_routes_back_and_other_tabs` |
| `test_before_acknowledgment_only_the_notice_is_open` | `tests/ui/test_react_security.py::test_signed_out_routes_and_notice_never_fetch_private_records`; `tests/ui/test_auth.py::test_stand_in_sign_in_gates_notice_and_keeps_session_on_reload` |
| `test_a_server_without_the_notice_operation_opens_nothing` | `tests/ui/test_react_security.py::test_signed_out_routes_and_notice_never_fetch_private_records` |
| `test_a_record_link_opens_the_evidence_page_for_a_live_session` | `tests/ui/test_react_records.py::test_record_links_survive_sign_in_notice_and_pasting_only_uses_the_id` |
| `test_a_signed_out_record_link_shows_how_to_return_and_asks_for_nothing` | `tests/ui/test_react_records.py::test_record_links_survive_sign_in_notice_and_pasting_only_uses_the_id` |
| `test_a_record_link_survives_the_notice_acknowledgment` | `tests/ui/test_react_records.py::test_record_links_survive_sign_in_notice_and_pasting_only_uses_the_id`; `tests/ui/test_auth.py::test_preview_sign_in_and_navigation_keep_the_new_basename` |
| `test_a_memory_not_in_effect_is_never_labelled_current` | `frontend/src/lib/format.test.ts::only calls an accepted, fresh, in-effect memory current` |
| `test_a_new_sign_in_starts_with_nothing_from_before` | `tests/test_react_signin.py::test_pkce_cookie_is_bound_single_use_and_rotated`; `tests/ui/test_react_security.py::test_two_accounts_see_identical_unknown_and_foreign_records_and_forget_failures` |
| `test_a_session_refused_by_a_page_call_lands_on_sign_in` | `tests/ui/test_react_security.py::test_unconfirmed_session_hides_everything_and_retry_recovers` |

## `tests/web/test_web_pages.py`

| Streamlit test | React counterpart or reason |
|---|---|
| `test_every_page_stays_honest_when_the_server_has_none_of_the_operations` | `tests/ui/test_react_security.py::test_signed_out_routes_and_notice_never_fetch_private_records`; `tests/ui/test_react_acceptance.py::test_missing_failed_or_malformed_reads_have_a_safe_reason_and_retry`; `tests/ui/test_home_connect.py::test_home_starts_with_setup_and_loads_demo_only_with_consent` |
| `test_a_failed_read_shows_a_safe_reason_and_retry` | `tests/ui/test_react_acceptance.py::test_missing_failed_or_malformed_reads_have_a_safe_reason_and_retry` |
| `test_a_session_refused_during_a_page_ends_the_session` | `tests/ui/test_react_security.py::test_unconfirmed_session_hides_everything_and_retry_recovers` |
| `test_stored_text_is_never_interpreted_as_markup` | `tests/ui/test_react_security.py::test_hostile_labels_and_values_are_literal_on_home_sources_history_and_conflicts`; `tests/ui/test_react_records.py::test_record_links_survive_sign_in_notice_and_pasting_only_uses_the_id`; `tests/ui/test_react_mesh.py::test_mesh_search_shows_stored_quotes_history_focus_and_same_document_links` |
| `test_ask_separates_current_truth_from_everything_else` | N/A. React has no Ask page. The Mesh checks disputed and historical answers. `tests/ui/test_react_mesh.py::test_mesh_dispute_chooses_no_winner_and_forget_clears_graph_and_quotes_in_the_other_tab` |
| `test_each_context_choice_fills_the_field_it_belongs_to` | N/A. The former Ask page is excluded. Mesh context choices have a browser counterpart. `tests/ui/test_react_mesh.py::test_mesh_applies_project_then_environment_without_losing_either` |
| `test_a_malformed_scope_is_refused_before_anything_is_sent` | N/A. The hidden Ask form is excluded. The contextual Add submission fixtures cover scope validation. `frontend/src/lib/submission.test.ts::duplicate scope key` |
| `test_unknown_foreign_and_malformed_records_look_the_same` | `tests/ui/test_react_security.py::test_two_accounts_see_identical_unknown_and_foreign_records_and_forget_failures`; `tests/ui/test_react_acceptance.py::test_direct_unknown_routes_and_foreign_record_shapes_remain_unavailable` |
| `test_add_memory_previews_without_storing_then_saves_once` | `tests/ui/test_react_records.py::test_conflict_shows_both_sides_and_contextual_add_reuses_key_after_a_lost_response` |
| `test_a_lost_answer_is_not_called_saved_and_resending_reuses_the_key` | `tests/ui/test_react_records.py::test_conflict_shows_both_sides_and_contextual_add_reuses_key_after_a_lost_response` |
| `test_a_missing_submit_operation_is_said_plainly` | `tests/ui/test_react_acceptance.py::test_source_context_opens_add_and_missing_submit_operation_is_explained` |
| `test_forget_needs_a_preview_and_an_explicit_irreversible_confirmation` | `tests/ui/test_react_acceptance.py::test_forget_cancel_has_no_effect_and_confirm_returns_a_receipt` |
| `test_cancelling_a_preview_changes_nothing` | `tests/ui/test_react_acceptance.py::test_forget_cancel_has_no_effect_and_confirm_returns_a_receipt` |
| `test_a_forget_that_is_not_confirmed_is_never_reported_as_done` | `tests/ui/test_react_records.py::test_forget_consumes_preview_and_clears_every_tab_after_a_lost_response` |
| `test_conflicts_offer_evidence_and_no_way_to_pick_a_winner` | `tests/ui/test_react_records.py::test_conflict_shows_both_sides_and_contextual_add_reuses_key_after_a_lost_response` |
| `test_history_sends_both_clocks_and_never_calls_the_past_current` | `tests/ui/test_react_records.py::test_history_uses_both_ist_clocks_and_separates_recorded_versions` |
| `test_coming_soon_is_text_only_and_covers_every_deferred_feature` | `tests/ui/test_home_connect.py::test_shell_keyboard_navigation_and_accurate_compatibility` |
| `test_agent_setup_gives_the_real_commands_and_claims_only_what_arrived` | `tests/ui/test_home_connect.py::test_connect_selects_safe_commands_downloads_and_reports_only_received` |
| `test_agent_setup_asks_for_a_period_only_to_restore` | `tests/ui/test_home_connect.py::test_connect_selects_safe_commands_downloads_and_reports_only_received` |
| `test_agent_setup_offers_nothing_when_the_package_cannot_be_assembled` | `tests/ui/test_home_connect.py::test_connect_keeps_an_unavailable_package_unoffered` |
| `test_the_mesh_page_says_when_the_component_is_absent` | N/A. React bundles the renderer in the Mesh chunk. A missing build returns 503, and the canvas-disabled browser state is tested. `tests/test_spa.py::test_missing_build_and_invalid_mode_are_safe`; `tests/ui/test_react_mesh.py::test_mesh_without_webgl_can_open_a_record_and_sign_out_clears_the_renderer` |
| `test_the_mesh_page_hands_the_component_only_the_server_payload` | `frontend/src/features/mesh/panels.test.ts::matches the Streamlit graph and panel fixtures exactly`; `tests/ui/test_react_mesh.py::test_mesh_search_shows_stored_quotes_history_focus_and_same_document_links` |
| `test_a_clicked_mesh_link_opens_the_record_in_the_same_session` | `tests/ui/test_react_mesh.py::test_mesh_search_shows_stored_quotes_history_focus_and_same_document_links` |
| `test_a_mesh_link_that_names_no_record_opens_nothing` | `tests/ui/test_react_mesh.py::test_mesh_failed_detail_retries_and_links_must_be_currently_offered` |
| `test_demo_data_is_loaded_only_after_agreeing` | `tests/ui/test_home_connect.py::test_home_starts_with_setup_and_loads_demo_only_with_consent` |
| `test_home_approved_section_is_first_and_exact` | `tests/ui/test_home_connect.py::test_home_starts_with_setup_and_loads_demo_only_with_consent`; `tests/ui/test_react_accessibility.py::test_desktop_pages_have_no_serious_axe_violations` |
| `test_colours_follow_the_theme_the_browser_shows` | `tests/ui/test_react_accessibility.py::test_desktop_pages_have_no_serious_axe_violations` |
| `test_home_locks_add_and_ask_and_says_how_to_do_both_through_an_agent` | `tests/ui/test_home_connect.py::test_home_starts_with_setup_and_loads_demo_only_with_consent`; `tests/ui/test_react_acceptance.py::test_home_caps_real_records_at_five_and_keeps_both_cards_locked` |
| `test_locked_pages_are_hidden_from_the_menu` | `tests/ui/test_react_acceptance.py::test_home_caps_real_records_at_five_and_keeps_both_cards_locked`; `tests/ui/test_react_acceptance.py::test_direct_unknown_routes_and_foreign_record_shapes_remain_unavailable` |
| `test_a_stored_session_still_leads_to_adding_a_memory_from_it` | `tests/ui/test_react_acceptance.py::test_source_context_opens_add_and_missing_submit_operation_is_explained` |
| `test_panel_is_inverse_in_both_themes` | `tests/ui/test_react_accessibility.py::test_desktop_pages_have_no_serious_axe_violations` |
| `test_home_first_run_keeps_setup_below_the_approved_section` | `tests/ui/test_home_connect.py::test_home_starts_with_setup_and_loads_demo_only_with_consent` |
| `test_home_working_mode_is_a_compact_snapshot` | `tests/ui/test_react_acceptance.py::test_home_caps_real_records_at_five_and_keeps_both_cards_locked` |
| `test_home_lists_at_most_five_records_without_fabricating_rows` | `tests/ui/test_react_acceptance.py::test_home_caps_real_records_at_five_and_keeps_both_cards_locked` |
| `test_home_failed_read_keeps_the_start_here_card` | `tests/ui/test_home_connect.py::test_home_failed_read_shows_retry_without_empty_state` |
| `test_home_conflicts_line_only_when_conflicts_are_listed` | `tests/ui/test_home_connect.py::test_connect_selects_safe_commands_downloads_and_reports_only_received`; `tests/ui/test_react_records.py::test_conflict_shows_both_sides_and_contextual_add_reuses_key_after_a_lost_response` |
| `test_opening_home_writes_nothing` | `tests/ui/test_home_connect.py::test_home_starts_with_setup_and_loads_demo_only_with_consent` |
| `test_home_preview_keeps_stored_text_literal` | `tests/ui/test_react_security.py::test_hostile_labels_and_values_are_literal_on_home_sources_history_and_conflicts` |
| `test_pages_have_a_consistent_subtitle` | `tests/ui/test_react_accessibility.py::test_desktop_pages_have_no_serious_axe_violations` |
| `test_sources_list_rows_are_compact_and_detail_retains_metadata` | `tests/ui/test_react_records.py::test_record_links_survive_sign_in_notice_and_pasting_only_uses_the_id`; `tests/ui/test_home_connect.py::test_connect_selects_safe_commands_downloads_and_reports_only_received` |
| `test_ask_keeps_optional_narrowing_disclosed_but_reachable` | N/A. The standalone Ask page and its controls are excluded. |
| `test_loading_bar_is_a_small_centred_monochrome_overlay` | N/A. This checks Streamlit's injected progress-bar HTML. React uses a status message and a loading indicator. |
| `test_progress_advances_on_real_steps_and_clears` | N/A. Streamlit's rerun step counter is specific to the rollback site. React displays state for the requests it makes. |
| `test_mesh_page_has_no_loading_bar` | N/A. This checks the absence of Streamlit's loading component. React shows the Mesh's real request and canvas states. `tests/ui/test_react_mesh.py::test_empty_real_mesh_explains_why_nothing_is_drawn` |
| `test_navigation_groups_cover_every_route_once` | `tests/ui/test_home_connect.py::test_shell_keyboard_navigation_and_accurate_compatibility`; `tests/ui/test_react_acceptance.py::test_home_caps_real_records_at_five_and_keeps_both_cards_locked` |

## `tests/mesh/test_mesh_find.py`

| Streamlit test | React counterpart or reason |
|---|---|
| `test_a_search_shows_the_stored_replacement_with_its_quote` | `tests/ui/test_react_mesh.py::test_mesh_search_shows_stored_quotes_history_focus_and_same_document_links` |
| `test_a_clicked_link_of_the_answer_opens_in_the_same_session` | `tests/ui/test_react_mesh.py::test_mesh_search_shows_stored_quotes_history_focus_and_same_document_links` |
| `test_words_that_match_nothing_light_nothing` | `tests/ui/test_react_mesh.py::test_mesh_context_choices_and_revision_change_remove_the_search` |
| `test_both_sides_of_a_dispute_are_answers_and_none_wins` | `tests/ui/test_react_mesh.py::test_mesh_dispute_chooses_no_winner_and_forget_clears_graph_and_quotes_in_the_other_tab` |
| `test_a_context_choice_asks_again_and_settles` | `tests/ui/test_react_mesh.py::test_mesh_context_choices_and_revision_change_remove_the_search` |
| `test_two_context_choices_in_turn_both_stay_applied` | `tests/ui/test_react_mesh.py::test_mesh_applies_project_then_environment_without_losing_either` |
| `test_an_answer_outside_a_cut_off_view_is_pinned_into_it` | `tests/ui/test_react_mesh.py::test_large_real_mesh_pins_the_old_answer_then_its_related_record` |
| `test_forget_drops_a_stored_search_and_leaves_nothing_of_it` | `tests/ui/test_react_mesh.py::test_mesh_dispute_chooses_no_winner_and_forget_clears_graph_and_quotes_in_the_other_tab`; `tests/ui/test_react_records.py::test_forget_consumes_preview_and_clears_every_tab_after_a_lost_response` |
| `test_a_new_submission_drops_the_search_with_the_message` | `tests/ui/test_react_mesh.py::test_mesh_context_choices_and_revision_change_remove_the_search` |
| `test_untrusted_requests_ask_and_fetch_nothing` | `frontend/src/features/mesh/panels.test.ts::accepts only the component's expected events and opens only links currently offered`; `tests/ui/test_react_mesh.py::test_mesh_failed_detail_retries_and_links_must_be_currently_offered` |
| `test_opening_another_users_or_an_unknown_memory_discloses_nothing` | `tests/ui/test_react_security.py::test_two_accounts_see_identical_unknown_and_foreign_records_and_forget_failures` |
| `test_two_identical_failures_are_two_messages` | `tests/ui/test_react_mesh.py::test_mesh_failed_ask_or_snapshot_keeps_the_view_and_an_explicit_retry` |
| `test_hostile_quotes_travel_as_text` | `tests/ui/test_react_mesh.py::test_mesh_search_shows_stored_quotes_history_focus_and_same_document_links` |
| `test_the_page_stays_usable_when_ask_is_unavailable` | `tests/ui/test_react_mesh.py::test_mesh_failed_ask_or_snapshot_keeps_the_view_and_an_explicit_retry` |
| `test_a_snapshot_that_cannot_be_read_drops_the_search` | `tests/ui/test_react_mesh.py::test_mesh_failed_ask_or_snapshot_keeps_the_view_and_an_explicit_retry` |
| `test_a_search_whose_asking_was_interrupted_is_asked_by_the_next_run` | N/A. React avoids repeating a POST if a search was interrupted. Its explicit retry is checked in Chromium. `tests/ui/test_react_mesh.py::test_mesh_failed_ask_or_snapshot_keeps_the_view_and_an_explicit_retry` |
| `test_a_refused_session_ends_and_keeps_no_search` | `tests/ui/test_react_security.py::test_unconfirmed_session_hides_everything_and_retry_recovers`; `tests/ui/test_react_security.py::test_signout_clears_private_routes_back_and_other_tabs` |
| `test_an_opened_memory_shows_its_history_quotes_and_relations` | `tests/ui/test_react_mesh.py::test_mesh_search_shows_stored_quotes_history_focus_and_same_document_links` |
| `test_forgetting_the_opened_memory_closes_it_without_content` | `tests/ui/test_react_mesh.py::test_mesh_dispute_chooses_no_winner_and_forget_clears_graph_and_quotes_in_the_other_tab`; `tests/ui/test_react_records.py::test_forget_consumes_preview_and_clears_every_tab_after_a_lost_response` |
| `test_a_relation_to_a_memory_outside_a_cut_off_view_pins_it` | `tests/ui/test_react_mesh.py::test_large_real_mesh_pins_the_old_answer_then_its_related_record` |
| `test_a_detail_that_cannot_be_read_now_is_tried_again` | `tests/ui/test_react_mesh.py::test_mesh_failed_detail_retries_and_links_must_be_currently_offered` |

## `tests/mesh/test_mesh_browser.py`

| Streamlit test | React counterpart or reason |
|---|---|
| `test_the_universe_is_drawn_and_a_pointed_cluster_lights` | Shared renderer scenario with the same name in `tests/ui/test_mesh_harness.py::test_shared_mesh_renderer`. |
| `test_levels_follow_zoom_with_hysteresis` | Shared renderer scenario with the same name in `tests/ui/test_mesh_harness.py::test_shared_mesh_renderer`. |
| `test_positions_survive_a_reload_and_new_data` | Shared renderer scenario with the same name in `tests/ui/test_mesh_harness.py::test_shared_mesh_renderer`. |
| `test_a_memory_that_changes_cluster_glides_there` | Shared renderer scenario with the same name in `tests/ui/test_mesh_harness.py::test_shared_mesh_renderer`. |
| `test_a_removed_record_loses_its_panel_at_once` | Shared renderer scenario with the same name in `tests/ui/test_mesh_harness.py::test_shared_mesh_renderer`. |
| `test_the_panel_the_evidence_view_and_focus` | Shared renderer scenario with the same name in `tests/ui/test_mesh_harness.py::test_shared_mesh_renderer`. |
| `test_find_in_view` | Shared renderer scenario with the same name in `tests/ui/test_mesh_harness.py::test_shared_mesh_renderer`. |
| `test_hostile_text_stays_text` | Shared renderer scenario with the same name in `tests/ui/test_mesh_harness.py::test_shared_mesh_renderer`. |
| `test_a_project_grouped_payload_still_draws` | Shared renderer scenario with the same name in `tests/ui/test_mesh_harness.py::test_shared_mesh_renderer`. |
| `test_without_a_canvas_the_records_stay_reachable` | Shared renderer scenario with the same name in `tests/ui/test_mesh_harness.py::test_shared_mesh_renderer`. |
| `test_the_page_gives_the_stage_the_width_and_the_evidence_link_keeps_the_session` | `tests/ui/test_react_mesh.py::test_mesh_search_shows_stored_quotes_history_focus_and_same_document_links` |

## `tests/mesh/test_mesh_ask_browser.py`

| Streamlit test | React counterpart or reason |
|---|---|
| `test_a_search_answers_with_quotes_the_record_has_history_and_forget_leaves_nothing` | `tests/ui/test_react_mesh.py::test_mesh_search_shows_stored_quotes_history_focus_and_same_document_links`; `tests/ui/test_react_mesh.py::test_mesh_dispute_chooses_no_winner_and_forget_clears_graph_and_quotes_in_the_other_tab` |
| `test_context_choices_hostile_quotes_and_the_answer_link` | `tests/ui/test_react_mesh.py::test_mesh_applies_project_then_environment_without_losing_either`; `tests/ui/test_react_mesh.py::test_mesh_search_shows_stored_quotes_history_focus_and_same_document_links` |

## `tests/test_signin.py`

| Streamlit test | React counterpart or reason |
|---|---|
| `test_start_binds_this_browser_and_leaks_no_secret` | `tests/test_react_signin.py::test_pkce_cookie_is_bound_single_use_and_rotated` |
| `test_the_starting_browser_completes_and_the_session_never_enters_a_url` | `tests/test_react_signin.py::test_pkce_cookie_is_bound_single_use_and_rotated` |
| `test_a_copied_callback_creates_nothing_and_does_not_burn_the_flow` | `tests/test_react_signin.py::test_pkce_cookie_is_bound_single_use_and_rotated` |
| `test_a_flow_works_once_and_expires` | `tests/test_react_signin.py::test_pkce_cookie_is_bound_single_use_and_rotated`; `tests/test_react_signin.py::test_pkce_forged_expired_and_ineligible_callbacks_fail_closed` |
| `test_an_ineligible_account_gets_no_session` | `tests/test_react_signin.py::test_pkce_forged_expired_and_ineligible_callbacks_fail_closed` |
| `test_a_record_link_is_returned_to_after_sign_in_and_stays_on_the_server` | `tests/test_react_signin.py::test_pkce_cookie_is_bound_single_use_and_rotated`; `tests/ui/test_react_records.py::test_record_links_survive_sign_in_notice_and_pasting_only_uses_the_id` |
| `test_anything_but_one_canonical_record_link_is_dropped` | `tests/test_react_signin.py::test_pkce_return_target_rejects_everything_except_one_canonical_record` |
| `test_a_return_address_cannot_be_added_at_the_callback` | `tests/test_react_signin.py::test_callback_query_cannot_override_the_stored_return_target` |
| `test_unconfigured_sign_in_says_so` | `tests/test_spa.py::test_both_modes_serve_react_with_csp_and_do_not_shadow_server_routes` |
