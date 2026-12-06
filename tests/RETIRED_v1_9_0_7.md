# Tests retired in 1.9.0.7 (Agent Zero port)

1.9.0.7 walks every call on the decision core (`kame_decide.py`, plan `PLAN_1.9.0.7.md` sections 1 and 2.2 A3). The
1.9.0.6 carousel, its race and the mechanisms only it reached are deleted. A test is retired here only when the rule
it pins was deleted or replaced by the plan; each group names what the old tests pinned, the rule that replaced it,
and the new tests that keep the promise the old ones made. A test is never retired to make a regression pass: a
promise the new rules break is reported, not retired (see "Not retired" at the end).

How: the old files stay as they were. `tests/retired_v1_9_0_7.py` lists each retired pytest test by
`file::test` (`RETIRED`, all parameters of a test together, or one `[parameter]` when the others still hold) and each retired check of a script suite
(`RETIRED_CHECKS`); `conftest.py` skips the listed tests with the reason below, and the four script suites'
`check()` prints a listed check as RETIRED with its reason instead of failing it. A failing test not listed is real.

Promises the triage found broken and restored instead of retiring (each with a 1.9.0.7 test): the answer watch of
1.9.0.1 A14 (text then silence is cut and continued), 1.8.2.9 G1 (no other model races a reply on the Responses
transport), the quiet bound's learning (1.8.4.3 A4: seeded from the rows, a sample at each watched win), the user's
`hedge_mode: off`, `hedge_max_legs`, `model_switch: never` and the ignore flag over the walk, and the one-model retry
clock once text is on the screen.

319 pytest tests and 5 script checks, in 19 groups.

## RACE (42)

- **What the old tests pinned:** the 1.8.x race: backups at `stream_triggers` (1.5x-2x the median first word), the hedge token budget, keys asked together while a pool runs dry, Faster's own dials, the raced attempt `_kame_raced_attempt`.
- **Rule that replaced it:** plan 1.4 L1-L10: a leg leaves when the leader is late for its model (L2 trigger, late and speed points), on another model first, within the 10% leg share (L6); a silent paid leg is never cut while none has won (L7); hedge_mode off and hedge_max_legs still cap the legs.
- **New tests keeping the promise:** test_v1_9_0_7_decide_wiring.py, test_v1_9_0_7_calls_every_leg.py, test_v1_9_0_7_decide_table.py, test_v1_9_0_7_decide_more_is_never_slower.py.

<details><summary>Old tests</summary>

- `test_v1_8_2_7_parity.py::test_hedging_disabled_is_one_key_at_a_time`
- `test_v1_8_2_7_parity.py::test_the_backup_trigger_is_seeded_from_recorded_first_words`
- `test_v1_8_2_7_review.py::test_h1_an_answer_beside_a_failure_in_one_tick_wins`
- `test_v1_8_2_7_review.py::test_h1_every_leg_refused_in_one_tick_is_judged`
- `test_v1_8_2_7_review.py::test_h2_a_large_prompt_is_never_burst`
- `test_v1_8_2_7_review.py::test_h2_per_minute_rests_never_start_a_burst`
- `test_v1_8_2_7_review.py::test_low_a_streamed_backup_win_is_counted`
- `test_v1_8_2_7_review.py::test_m2_a_backup_is_never_a_retired_key`
- `test_v1_8_2_7_review.py::test_n1_keys_refused_inside_a_burst_still_hand_back_a_plan_refusal`
- `test_v1_8_2_7_review.py::test_n2_a_leg_failing_beside_the_winners_first_word_is_judged`
- `test_v1_8_2_7_review.py::test_n4_a_real_failure_is_not_lost_to_a_cancelled_leg`
- `test_v1_8_2_7_review.py::test_n6_a_burst_win_is_not_a_backup_win`
- `test_v1_8_2_7_review.py::test_p1_refusals_in_a_race_that_ended_empty_still_count`
- `test_v1_8_2_7_review.py::test_p3_a_request_fault_on_a_losing_leg_rests_no_key`
- `test_v1_8_2_7_speed_fallback.py::test_a_backup_that_fails_is_judged_on_its_own_key`
- `test_v1_8_2_7_speed_fallback.py::test_a_pool_running_dry_asks_keys_together`
- `test_v1_8_2_7_speed_fallback.py::test_a_silent_first_word_gets_a_backup_and_the_first_to_speak_wins`
- `test_v1_8_2_7_speed_fallback.py::test_a_slow_background_call_gets_one_backup`
- `test_v1_8_2_7_speed_fallback.py::test_speed_boost_off_never_races`
- `test_v1_8_2_7_speed_fallback.py::test_timeouts_without_a_list_keep_rotating`
- `test_v1_8_2_7_speed_fallback.py::test_two_timeouts_in_a_row_switch_model`
- `test_v1_8_2_9_faster_mode.py::test_a_429_on_a_backup_leg_steps_faster_back_too`
- `test_v1_8_2_9_faster_mode.py::test_a_quota_refusal_on_any_leg_steps_faster_back_for_ten_minutes`
- `test_v1_8_2_9_faster_mode.py::test_balanced_triggers_are_unchanged`
- `test_v1_8_2_9_faster_mode.py::test_faster_cold_start_is_half_the_classes_number`
- `test_v1_8_2_9_faster_mode.py::test_faster_hedges_a_non_streamed_call_at_three_quarters_of_the_threshold`
- `test_v1_8_2_9_faster_mode.py::test_faster_never_fires_from_dispatch`
- `test_v1_8_2_9_faster_mode.py::test_faster_spends_three_times_balanceds_budget_and_no_more`
- `test_v1_8_2_9_faster_mode.py::test_faster_stream_triggers_follow_the_median`
- `test_v1_8_2_9_faster_mode.py::test_the_faster_budget_never_passes_a_hundred_percent`
- `test_v1_8_2_9_speed_ledger.py::test_the_engine_counts_a_backup_on_ten_replies_as_ten_percent`
- `test_v1_8_3_1_live_line.py::test_a_backup_key_racing_the_first_says_so`
- `test_v1_8_3_1_reply_rows.py::test_a_backup_key_that_answered_first_says_so`
- `test_v1_8_4_0_race_reserve.py::test_a_cross_leg_whose_only_ordinary_key_answers_503_ends_without_asking_the_reserve`
- `test_v1_8_4_0_race_reserve.py::test_a_leg_that_is_not_a_race_leg_may_take_the_reserve_key`
- `test_v1_8_4_0_race_reserve.py::test_a_widen_past_the_slow_bound_joins_on_the_reserve_key_and_no_leg_is_cut`
- `test_v1_8_4_0_race_reserve.py::test_the_reply_itself_may_still_take_the_reserve_key`
- `test_v1_8_4_0_reserve.py::test_backup_picks_leave_everything_when_all_are_reserved`
- `test_v1_8_4_0_reserve.py::test_never_a_backup_and_never_in_a_burst`
- `test_v1_8_4_3_quiet_guard.py::test_a7_10_the_1615_replay_a_503_a_silent_try_a_backup_that_thinks_then_goes_quiet`
- `test_v1_8_4_3_quiet_guard.py::test_r3_a_leg_cut_at_the_provisional_claim_is_measured_to_that_instant`
- `test_v1_9_0_3_silent_wait.py::test_a_backup_key_asking_too_is_told`

</details>

## CROSS (32)

- **What the old tests pinned:** the next model of the list joining a silent reply at the 1.8.x cross clock (`_KAME_CROSS_*`, widen at the slow bound, busy cross, race picks by record, the failed-leg replacement of 1.9.0.4).
- **Rule that replaced it:** plan 1.4 L2 (the leg goes to another model first, at the trigger, late or speed point) and L9 (a refused leg is replaced at once).
- **New tests keeping the promise:** test_v1_9_0_7_decide_wiring.py (legs only to models that are ok; the silent leader is cut only at the win), test_v1_9_0_7_calls_every_leg.py.

<details><summary>Old tests</summary>

- `test_v1_8_2_8.py::test_a_first_model_in_time_is_never_raced`
- `test_v1_8_2_8.py::test_saver_never_races_another_model`
- `test_v1_8_2_8.py::test_the_chat_model_listed_again_is_never_raced_against_itself`
- `test_v1_8_2_8.py::test_when_the_raced_model_is_silent_too_the_one_after_it_joins`
- `test_v1_8_2_9_silent_two_models.py::test_a_model_keeps_the_reply_waiting_only_to_its_own_late_point`
- `test_v1_8_3_1_any_model.py::test_and_the_last_one_after_that`
- `test_v1_8_4_3_busy_cross.py::test_1_a_503_then_a_silent_retry_is_raced_by_the_next_model_at_once`
- `test_v1_8_4_3_busy_cross.py::test_2_when_the_retry_answers_first_nothing_is_noted_against_either_model`
- `test_v1_8_4_3_busy_cross.py::test_7_the_second_cross_entry_keeps_its_own_time`
- `test_v1_8_4_3_busy_cross.py::test_8_under_the_quiet_watch_the_busy_cross_leg_that_thinks_and_goes_quiet_is_rescued`
- `test_v1_8_4_3_quiet_guard.py::test_a7_4_a_rescue_silent_past_its_late_point_makes_rescue_two_start_then`
- `test_v1_8_4_3_quiet_guard.py::test_a7_4_a_thinking_rescue_keeps_the_next_model_away`
- `test_v1_8_4_3_quiet_guard.py::test_a7_4_never_a_third_rescue`
- `test_v1_8_4_3_quiet_guard.py::test_r1_a_next_model_joined_at_the_timer_that_thinks_and_fails_rotates_the_reply`
- `test_v1_9_0_3_silent_wait.py::test_a_raced_reply_ends_on_a_coarse_clock_as_it_does_on_a_fine_one`
- `test_v1_9_0_4_race_picks.py::test_a_candidate_slower_than_main_keeps_todays_time`
- `test_v1_9_0_4_race_picks.py::test_a_failing_model_whose_retest_is_due_may_race`
- `test_v1_9_0_4_race_picks.py::test_a_remembered_failing_model_is_left_out_and_the_next_one_races`
- `test_v1_9_0_4_race_picks.py::test_balanced_joins_at_its_own_median_first_word`
- `test_v1_9_0_4_race_picks.py::test_beaten_inside_its_own_time_the_main_model_keeps_a_clean_record`
- `test_v1_9_0_4_race_picks.py::test_faster_joins_at_half_its_median`
- `test_v1_9_0_4_race_picks.py::test_main_with_nothing_learned_takes_any_learned_model_first`
- `test_v1_9_0_4_race_picks.py::test_never_later_than_todays_after`
- `test_v1_9_0_4_race_picks.py::test_nothing_learned_about_the_candidate_keeps_todays_time`
- `test_v1_9_0_4_race_picks.py::test_saver_races_nothing`
- `test_v1_9_0_4_race_picks.py::test_the_faster_listed_model_answers_first_and_its_reply_is_returned`
- `test_v1_9_0_4_race_picks.py::test_the_fastest_learned_model_comes_first_even_fourth_in_the_list`
- `test_v1_9_0_4_race_picks.py::test_the_floor_in_balanced_is_two_seconds`
- `test_v1_9_0_4_race_picks.py::test_the_main_model_listed_again_is_never_raced_against_itself`
- `test_v1_9_0_4_race_picks.py::test_the_off_switch_keeps_the_1_9_0_3_order_and_timing`
- `test_v1_9_0_4_race_picks.py::test_the_second_leg_steps_after_the_first_and_the_085_cut_stays`
- `test_v1_9_0_4_race_picks.py::test_unknown_models_keep_list_order_and_slower_ones_come_last`

</details>

## SWITCH (64)

- **What the old tests pinned:** the 1.8.2.8 automatic switch: the slow bound (`_KAME_SLOW_*`), `failover_after_seconds`, two timeouts in a row, `_kame_switch_model` and its hop.
- **Rule that replaced it:** plan 1.3: the ranked list (R1-R6) decides the model of every request; a slow main yields first place for its slow window (R1a, `note_win`); a busy model moves the reply at once (1.1 model_busy).
- **New tests keeping the promise:** test_v1_9_0_7_decide_wiring.py (R1a slow window; a 503 moves the model), test_v1_9_0_7_model_400_walk.py.

<details><summary>Old tests</summary>

- `test_v1_8_2_7_speed_fallback.py::test_inside_a_fallback_call_the_list_is_not_walked_again`
- `test_v1_8_2_7_speed_fallback.py::test_never_switch_once_the_answer_has_started`
- `test_v1_8_2_8.py::test_a_background_call_never_falls_back_for_slowness`
- `test_v1_8_2_8.py::test_a_next_model_that_fails_never_rests_the_first_models_keys`
- `test_v1_8_2_8.py::test_a_next_model_win_is_not_recorded_on_the_first_pool`
- `test_v1_8_2_8.py::test_a_raced_model_keeps_its_own_whole_bound`
- `test_v1_8_2_8.py::test_a_silent_model_falls_back_at_its_slow_bound`
- `test_v1_8_2_8.py::test_a_slow_model_is_left_alone_for_minutes`
- `test_v1_8_2_8.py::test_after_my_time_still_moves_a_busy_model_at_once`
- `test_v1_8_2_8.py::test_an_overloaded_model_moves_to_the_next_model_after_two_keys`
- `test_v1_8_2_8.py::test_inside_the_busy_window_the_next_call_moves_without_a_request`
- `test_v1_8_2_8.py::test_never_keeps_the_overloaded_model`
- `test_v1_8_2_8.py::test_never_waits_for_a_slow_model`
- `test_v1_8_2_8.py::test_set_time_is_the_users_number_and_automatic_learns`
- `test_v1_8_2_8.py::test_the_next_model_races_a_silent_reply_and_answers_it`
- `test_v1_8_2_8.py::test_when_the_next_model_is_known_slow_too_the_first_is_waited_for`
- `test_v1_8_2_8.py::test_without_a_list_a_slow_model_is_waited_for`
- `test_v1_8_2_8.py::test_without_a_list_an_overloaded_model_rotates_one_key_at_a_time`
- `test_v1_8_2_9_not_applicable.py::test_chat_completions_still_races_the_next_model`
- `test_v1_8_2_9_not_applicable.py::test_no_model_of_the_list_races_a_reply_on_the_responses_transport`
- `test_v1_8_2_9_review_fixes.py::test_m1_a_stop_in_the_middle_of_the_race_line_gives_the_heading_back`
- `test_v1_8_2_9_silent_two_models.py::test_a_first_word_before_the_bound_widens_and_cuts_nothing`
- `test_v1_8_2_9_silent_two_models.py::test_never_more_than_three_models_raced_for_one_reply`
- `test_v1_8_2_9_silent_two_models.py::test_the_extended_bound_is_the_raced_models_own_late_point_never_the_old_whole_bound`
- `test_v1_8_2_9_silent_two_models.py::test_the_primary_and_the_first_raced_model_silent_the_next_free_model_joins_at_the_slow_bound`
- `test_v1_8_2_9_silent_two_models.py::test_when_no_other_model_could_answer_nothing_is_cut_and_the_reply_arrives`
- `test_v1_8_2_9_status_line.py::test_a_slow_model_raced_by_the_next_one_is_said_and_given_back`
- `test_v1_8_2_9_status_view.py::test_the_fallback_view_names_busy_and_slow_models_and_when_they_are_asked_again`
- `test_v1_8_3_0_main_model_rule.py::test_the_other_ways_the_list_joins_a_reply_serve_the_model_in_use`
- `test_v1_8_3_1_any_model.py::test_text_already_on_screen_forbids_the_switch`
- `test_v1_8_3_1_any_model.py::test_the_other_ways_the_list_joins_a_reply_serve_the_picked_model_too`
- `test_v1_8_3_1_live_line.py::test_a_ladder_model_answering_for_the_one_in_use_says_so`
- `test_v1_8_3_1_live_line.py::test_the_view_carries_what_the_page_needs_to_say_the_same_line`
- `test_v1_8_3_1_reply_rows.py::test_the_hops_the_engine_makes_carry_their_reason`
- `test_v1_8_3_1_reply_rows.py::test_the_reason_is_one_short_word`
- `test_v1_8_3_1_review_r1.py::test_r14_when_the_next_model_leads_the_race_the_line_says_who_answers_instead`
- `test_v1_8_3_1_review_r1.py::test_r17_a_stand_in_that_waits_for_a_key_says_every_key_is_resting`
- `test_v1_8_3_1_review_r1.py::test_r7_a_model_the_reply_already_left_is_not_a_candidate_inside_a_hop`
- `test_v1_8_3_1_review_r1.py::test_r7_the_walk_hands_each_hop_the_models_it_has_left`
- `test_v1_8_3_1_review_r1.py::test_r7_the_widen_and_the_slow_watch_inside_a_hop_skip_the_visited_models`
- `test_v1_8_4_0_race_reserve.py::test_the_race_flag_is_true_for_the_cross_leg_and_false_for_the_widen`
- `test_v1_8_4_2_leg_busy_avoid.py::test_a_429_on_the_raced_leg_is_not_busy_and_the_model_stays_a_candidate`
- `test_v1_8_4_2_leg_busy_avoid.py::test_a_bad_request_is_not_busy`
- `test_v1_8_4_2_leg_busy_avoid.py::test_a_leg_that_ended_with_its_own_carousels_last_busy_refusal_counts`
- `test_v1_8_4_2_leg_busy_avoid.py::test_a_leg_that_stopped_for_a_reserve_key_is_not_busy`
- `test_v1_8_4_2_leg_busy_avoid.py::test_a_model_whose_own_carousel_already_opened_its_window_is_not_counted_twice`
- `test_v1_8_4_2_leg_busy_avoid.py::test_the_avoid_list_is_this_replys_only`
- `test_v1_8_4_2_leg_busy_avoid.py::test_the_model_that_refused_busy_beside_the_reply_is_not_handed_the_same_reply`
- `test_v1_8_4_2_leg_busy_avoid.py::test_the_same_model_twice_is_listed_once`
- `test_v1_8_4_2_leg_busy_avoid.py::test_with_nothing_else_in_the_list_the_ladder_is_empty_as_today`
- `test_v1_8_4_3_busy_cross.py::test_6_an_entry_already_refused_busy_as_a_race_leg_in_this_reply_is_not_the_one_moved`
- `test_v1_9_0_4_replace_failed_leg.py::test_a_one_key_pool_starts_nothing`
- `test_v1_9_0_4_replace_failed_leg.py::test_a_raced_leg_that_503s_is_replaced_at_once_and_the_replacements_answer_wins`
- `test_v1_9_0_4_replace_failed_leg.py::test_a_replacement_needs_another_key_of_that_model_that_is_ready`
- `test_v1_9_0_4_replace_failed_leg.py::test_every_key_already_used_starts_nothing`
- `test_v1_9_0_4_replace_failed_leg.py::test_no_replacement_when_the_request_itself_was_refused`
- `test_v1_9_0_4_replace_failed_leg.py::test_only_one_replacement_per_model_per_race`
- `test_v1_9_0_4_replace_failed_leg.py::test_saver_and_the_off_list_race_nothing_so_nothing_is_replaced`
- `test_v1_9_0_4_replace_failed_leg.py::test_the_failed_legs_verdict_is_applied_before_the_replacement_runs`
- `test_v1_9_0_4_replace_failed_leg.py::test_the_other_key_resting_starts_nothing`
- `test_v1_9_0_4_replace_failed_leg.py::test_the_replacement_avoids_the_keys_the_failed_leg_used`
- `test_v1_9_0_6_walk_the_list.py::test_a_raced_model_that_fails_twice_lets_the_next_model_of_the_list_join`
- `test_v1_9_0_6_walk_the_list.py::test_a_raced_model_that_said_busy_is_remembered_so_the_next_reply_skips_it`
- `test_v1_9_0_6_walk_the_list.py::test_without_a_next_model_the_race_waits_for_the_home_model_as_before`

</details>

## SILENCE (11)

- **What the old tests pinned:** the first-token wait that cut a lone silent request (`_kame_silence_for`, automatic / timed / Off = 120 s).
- **Rule that replaced it:** plan 1.4 L7: a silent paid request is never cut while no other answered; past LEG_CEILING_S it is a dead connection.
- **New tests keeping the promise:** test_v1_9_0_7_decide_wiring.py (the silent leader is cut only at the win).

<details><summary>Old tests</summary>

- `test_v1_8_2_7_parity.py::test_a_silent_key_is_dropped_after_the_first_token_wait`
- `test_v1_8_2_7_parity.py::test_the_first_token_wait_leaves_a_local_model_alone`
- `test_v1_8_2_8.py::test_a_long_prompt_gets_more_patience_and_a_thinking_model_a_generous_floor`
- `test_v1_8_2_8.py::test_the_first_token_wait_modes`
- `test_v1_8_3_1_clocks.py::test_a_timed_wait_of_zero_is_off_and_means_the_same`
- `test_v1_8_3_1_clocks.py::test_off_is_120_seconds_named_beside_the_setting`
- `test_v1_8_3_1_clocks.py::test_off_leaves_a_local_model_and_a_background_stream_alone`
- `test_v1_8_3_1_clocks.py::test_the_words_of_the_setting_say_120_seconds_everywhere_they_are_written` (2026-12-06: the words now say what this port does, Set time and Off work as Automatic; `test_v1_9_0_7_first_word_help.py`)
- `test_v1_8_3_1_review_r1.py::test_r5_a_long_prompt_still_asks_for_more_patience_up_to_the_ceiling`
- `test_v1_8_3_1_review_r1.py::test_r5_automatic_waits_hermes_120_seconds_for_both_classes`
- `test_v1_9_0_3_words.py::test_the_first_word_wait_help_states_the_numbers_the_code_uses`

</details>

## PROBE (80)

- **What the old tests pinned:** the 1.8.2.9-1.9.0.5 ways back to a busy model: busy windows and their tail, the start probe and its judge, circle back, the retest and retest-beside, remembered trouble at the start, leg-busy, the probe helpers.
- **Rule that replaced it:** plan 1.3 R5/R6: a model that said 503 is `busy` in the ledger and is asked again only on its probe schedule (beside a working reply when it would lead; alone on the retry path, at most RETRY_CAP_S after its 503).
- **New tests keeping the promise:** test_v1_9_0_7_decide_wiring.py (503: busy, no second key), test_v1_9_0_7_calls_every_leg.py (a probe row), test_v1_9_0_6_never_stop.py.

<details><summary>Old tests</summary>

- `test_v1_8_2_9_circle_back.py::test_a_background_call_never_walks_the_list_while_the_best_model_is_busy`
- `test_v1_8_2_9_circle_back.py::test_a_budgeted_background_call_asks_the_list_only_in_its_two_walks`
- `test_v1_8_2_9_circle_back.py::test_a_busy_best_model_is_asked_on_a_clock_not_once_per_key_round_trip`
- `test_v1_8_2_9_circle_back.py::test_a_list_model_back_at_25_seconds_answers_by_the_second_ask`
- `test_v1_8_2_9_circle_back.py::test_a_list_model_that_recovered_answers_at_the_next_ask_not_thirty_seconds_later`
- `test_v1_8_2_9_circle_back.py::test_never_keeps_rotating_the_best_models_own_keys_exactly_as_before`
- `test_v1_8_2_9_circle_back.py::test_text_already_on_the_screen_never_circles_and_never_leaves_the_model`
- `test_v1_8_2_9_circle_back.py::test_two_conversations_on_the_same_busy_model_ask_it_once_per_twenty_seconds_together`
- `test_v1_8_2_9_circle_back.py::test_when_the_best_and_the_next_model_are_both_due_the_best_is_asked_first`
- `test_v1_8_2_9_probe_helpers.py::test_a_claim_is_atomic_exactly_one_conversation_gets_the_ask`
- `test_v1_8_2_9_probe_helpers.py::test_a_model_that_is_not_busy_is_always_due`
- `test_v1_8_2_9_probe_helpers.py::test_circle_due_in_counts_a_skip_listed_entry_until_its_skip_ends`
- `test_v1_8_2_9_probe_helpers.py::test_circle_due_in_counts_the_wait_for_a_resting_pool`
- `test_v1_8_2_9_probe_helpers.py::test_circle_due_in_names_the_soonest_model_and_is_zero_when_one_can_be_asked`
- `test_v1_8_2_9_probe_helpers.py::test_circle_due_in_ties_go_to_the_best_model_in_list_order`
- `test_v1_8_2_9_probe_helpers.py::test_the_stamp_is_found_under_the_other_spelling`
- `test_v1_8_2_9_review_fixes.py::test_l7_the_first_busy_answer_after_a_window_reopens_it_once_and_the_key_rests_one_second`
- `test_v1_8_2_9_start_probe.py::test_a_503_from_the_probe_doubles_the_window`
- `test_v1_8_2_9_start_probe.py::test_a_busy_and_due_best_model_is_asked_at_the_same_instant_as_the_next_model`
- `test_v1_8_2_9_start_probe.py::test_losing_the_start_race_is_not_proof_that_the_best_model_is_busy`
- `test_v1_8_2_9_start_probe.py::test_replies_every_five_seconds_probe_the_best_model_at_most_three_times_in_a_minute`
- `test_v1_8_2_9_start_probe.py::test_responses_mode_with_native_tools_makes_no_probe_and_no_cross_leg`
- `test_v1_8_2_9_start_probe.py::test_saver_never_asks_the_busy_model_beside_the_reply`
- `test_v1_8_2_9_start_probe.py::test_the_start_probe_needs_everything_it_says`
- `test_v1_8_3_1_any_model.py::test_the_circle_looks_back_up_the_ladder_main_included`
- `test_v1_8_4_0_race_reserve.py::test_no_start_probe_when_only_a_reserve_key_of_the_busy_model_is_free`
- `test_v1_8_4_0_race_reserve.py::test_the_start_probe_still_runs_when_an_ordinary_key_is_free`
- `test_v1_8_4_0_storm_tail.py::test_a_503_from_the_probe_in_the_tail_doubles_the_window_and_the_reply_is_unharmed`
- `test_v1_8_4_0_storm_tail.py::test_a_doubled_window_has_a_longer_tail`
- `test_v1_8_4_0_storm_tail.py::test_a_model_that_never_had_a_window_has_no_tail`
- `test_v1_8_4_0_storm_tail.py::test_a_reply_in_the_tail_starts_on_the_next_model_and_asks_the_best_beside_it`
- `test_v1_8_4_0_storm_tail.py::test_replies_a_minute_apart_through_a_five_minute_storm_start_at_once_from_the_second_on`
- `test_v1_8_4_0_storm_tail.py::test_the_busy_state_other_callers_read_is_unchanged_by_the_tail`
- `test_v1_8_4_0_storm_tail.py::test_the_probe_is_stamped_so_the_tail_asks_at_most_once_per_twenty_seconds`
- `test_v1_8_4_2_judged_probe.py::test_a_cancelled_turn_does_not_end_the_judge_it_ends_by_its_deadline`
- `test_v1_8_4_2_judged_probe.py::test_a_probe_silent_to_thirty_seconds_opens_the_window`
- `test_v1_8_4_2_judged_probe.py::test_a_probe_that_ends_normally_before_the_reply_does_is_heard_too`
- `test_v1_8_4_2_judged_probe.py::test_a_probe_that_fails_with_a_503_goes_the_normal_failure_path`
- `test_v1_8_4_2_judged_probe.py::test_a_probe_that_speaks_late_is_heard_and_the_best_model_is_back`
- `test_v1_8_4_2_judged_probe.py::test_a_probe_that_wins_the_race_is_the_reply_and_is_not_judged`
- `test_v1_8_4_2_judged_probe.py::test_an_empty_delta_is_no_word_and_the_probe_goes_silent`
- `test_v1_8_4_2_judged_probe.py::test_reasoning_is_a_working_token`
- `test_v1_8_4_2_judged_probe.py::test_the_next_reply_starts_on_the_best_model_that_answered_again`
- `test_v1_8_4_2_judged_probe.py::test_the_race_never_leaves_a_judge_without_a_deadline`
- `test_v1_8_4_2_judged_probe.py::test_the_reply_is_not_touched_by_the_kept_probe`
- `test_v1_8_4_2_remembered_trouble.py::test_a_risky_best_model_starts_the_reply_on_the_next_model_and_is_asked_beside`
- `test_v1_8_4_2_remembered_trouble.py::test_a_window_that_is_open_is_the_old_rule_not_the_memory`
- `test_v1_8_4_2_remembered_trouble.py::test_every_model_risky_the_choice_is_todays`
- `test_v1_8_4_2_remembered_trouble.py::test_one_event_per_risky_reply_says_the_counts_and_who_starts`
- `test_v1_8_4_2_remembered_trouble.py::test_risky_and_the_probe_not_due_the_next_model_alone_no_request_on_the_best`
- `test_v1_8_4_2_remembered_trouble.py::test_the_ask_of_a_risky_model_is_stamped_once_per_twenty_seconds`
- `test_v1_8_4_2_remembered_trouble.py::test_the_best_model_failing_two_replies_in_a_row_becomes_risky`
- `test_v1_8_4_2_remembered_trouble.py::test_the_handover_start_says_it_too_without_asking_beside`
- `test_v1_8_4_2_remembered_trouble.py::test_the_second_model_risky_too_the_third_is_the_target`
- `test_v1_8_4_3_quiet_guard.py::test_r6_a_model_refused_busy_in_this_reply_is_readmitted_only_after_the_probe_clock`
- `test_v1_8_4_3_retest.py::test_inside_a_busy_window_or_its_tail_it_stays_every_twenty_seconds`
- `test_v1_8_4_3_retest.py::test_k2_keeps_the_twenty_second_clock_of_1842`
- `test_v1_8_4_3_retest.py::test_the_ask_beside_backs_off_20_40_80_160_then_every_five_minutes`
- `test_v1_8_4_3_retest.py::test_the_home_model_with_an_old_failure_is_still_asked_beside_s1_kept`
- `test_v1_8_4_3_retest.py::test_the_kill_switch_is_unchanged`
- `test_v1_8_4_3_retest.py::test_the_start_probe_waits_its_back_off_before_it_asks_a_dead_best_model_again`
- `test_v1_9_0_1_matrix.py::test_a13_1_the_rule_counts_every_key_the_pool_has_at_most_two`
- `test_v1_9_0_1_matrix.py::test_a13_2_a_one_key_user_whose_model_says_503_is_handed_over_at_once`
- `test_v1_9_0_2_retest_beside.py::test_a_fresh_failure_is_not_asked_beside`
- `test_v1_9_0_2_retest_beside.py::test_a_second_look_heard_after_the_reply_clears_the_model`
- `test_v1_9_0_2_retest_beside.py::test_a_silent_second_look_counts_and_the_next_waits_longer`
- `test_v1_9_0_2_retest_beside.py::test_the_start_goes_to_the_healthy_model_and_the_retest_is_asked_beside_at_once`
- `test_v1_9_0_5_chat_notice.py::test_a_refused_re_test_shows_its_number_and_the_key_it_asked`
- `test_v1_9_0_5_chat_notice.py::test_the_notice_is_gone_when_the_answer_comes_back`
- `test_v1_9_0_5_retest.py::test_a_background_job_never_re_tests`
- `test_v1_9_0_5_retest.py::test_a_healthy_provider_behind_a_daily_label_answers_at_about_twenty_seconds`
- `test_v1_9_0_5_retest.py::test_a_provider_that_really_refuses_is_asked_at_20_60_140_300_600_900_and_no_more`
- `test_v1_9_0_5_retest.py::test_a_refused_re_test_goes_through_the_normal_path_and_rests_the_key_again`
- `test_v1_9_0_5_retest.py::test_a_stated_deadline_is_never_re_tested`
- `test_v1_9_0_5_retest.py::test_a_stop_during_the_wait_or_during_the_re_test_leaves_nothing_claimed`
- `test_v1_9_0_5_retest.py::test_at_most_one_re_test_is_in_flight_per_identity`
- `test_v1_9_0_5_retest.py::test_money_auth_and_server_holds_are_never_picked`
- `test_v1_9_0_5_retest.py::test_nothing_is_re_tested_when_a_key_is_back_within_the_first_interval`
- `test_v1_9_0_5_retest.py::test_the_soonest_key_goes_first_and_a_reserve_key_goes_last`
- `test_v1_9_0_5_retest.py::test_who_sized_a_hold_is_stored_on_the_key_and_forgotten_on_an_answer`

</details>

## BUSY503 (8)

- **What the old tests pinned:** 1.8.x rotation on a 503: the next key of the same model at once, so N requests in M seconds.
- **Rule that replaced it:** plan 1.1 model_busy: no other key of that model in the call; the next ranked model at once; with no other model the same one is asked again on ONLY_RETRY_S (15 s, then 30, 60, 120).
- **New tests keeping the promise:** test_v1_9_0_7_decide_wiring.py, test_v1_9_0_7_kept_promises.py (an unbudgeted call keeps asking a busy model; text on the screen keeps the reply on its model).

<details><summary>Old tests</summary>

- `test_v1_8_2_9_aux_budget.py::test_an_unknown_job_is_never_budgeted`
- `test_v1_8_2_9_aux_budget.py::test_the_chat_is_never_budgeted`
- `test_v1_8_2_9_aux_budget.py::test_the_unbounded_switch_brings_back_the_old_wait`
- `test_v1_8_2_9_review_fixes.py::test_n2_the_stop_text_and_the_event_name_the_requests_really_sent`
- `test_v1_8_2_9_review_fixes.py::test_n3_a_one_second_blip_costs_a_background_job_seconds_not_a_probe_clock`
- `test_v1_8_4_3_busy_cross.py::test_5_hedge_mode_off_never_switch_and_a_background_job_run_the_retry_alone`
- `test_v1_9_0_1_matrix.py::test_a13_4_two_keys_still_need_two_busy_keys`
- `test_v1_0_4_v21.py (script) check "B rotation is fast (no inherited retry/backoff delay)"`

</details>

## SLEEP (14)

- **What the old tests pinned:** the exhaustion sleep `_kame_sleep_on_exhaustion` (its slices, padding, early wake, the hooks tests set on it).
- **Rule that replaced it:** plan 1.5: a wait happens only when nothing can be asked; it ends at the soonest lock end, copy gap, probe, key rest or bucket reset, and keys the pool holds are mirrored into the call each step.
- **New tests keeping the promise:** test_v1_9_0_7_kept_promises.py (a spent day waits with the line on), test_v1_9_0_7_billing.py, test_v1_8_2_9_status_line.py, test_v1_9_0_6_never_stop.py.

<details><summary>Old tests</summary>

- `test_v1_8_1_1_reliability.py::test_exhaustion_sleep_wakes_after_reset`
- `test_v1_8_1_2.py::test_a0_empty_balance_still_waits`
- `test_v1_8_1_2.py::test_a0_plan_without_the_service_is_handed_back_once_every_key_said_so`
- `test_v1_8_1_2.py::test_resting_wait_keeps_its_padding_on_ordinary_expiry`
- `test_v1_8_1_2.py::test_resting_wait_still_wakes_on_early_recovery`
- `test_v1_8_2_7_review.py::test_m4_a_background_stream_never_switches`
- `test_v1_8_2_7_speed_fallback.py::test_a_closed_door_without_a_list_rests_the_whole_pool`
- `test_v1_8_2_7_speed_fallback.py::test_a_short_rest_waits_instead_of_switching`
- `test_v1_8_2_7_speed_fallback.py::test_background_calls_never_switch_model`
- `test_v1_8_2_7_speed_fallback.py::test_failover_zero_never_switches`
- `test_v1_8_2_7_speed_fallback.py::test_max_total_wait_stops_waiting`
- `test_v1_8_2_7_speed_fallback.py::test_no_list_waits_as_before`
- `test_v1_8_3_1_any_model.py::test_never_and_the_ignore_flag_forbid_every_switch`
- `test_v1_2_0.py (script) check "F1 the notice is refreshed from inside the sleep slices (a live countdown)"`

</details>

## PACE (3)

- **What the old tests pinned:** the 1.9.0.6 payload pace (2-30 s holds per payload fingerprint) and its numbers.
- **Rule that replaced it:** plan 1.1 identical_lock: no copy of the conversation goes to the domain for LOCK_HOLD_S (40 s) after a refused copy; other domains answer meanwhile; the conversation fingerprint is the core's.
- **New tests keeping the promise:** test_v1_9_0_7_decide_wiring.py (the lock holds Google while another provider answers), test_v1_9_0_7_kept_promises.py (no flood).

<details><summary>Old tests</summary>

- `test_v1_9_0_6_identical_payload.py::test_the_owners_0743_the_limit_is_on_and_the_reply_waits_instead_of_rotating`
- `test_v1_9_0_6_identical_payload.py::test_the_pace_itself`
- `test_v1_9_0_6_identical_payload.py::test_the_payload_is_the_messages`

</details>

## MOVE (2)

- **What the old tests pinned:** 1.9.0.6's 'half of a large pool refusing moves the reply' (`_kame_refused_widely`) and its raced-model walk.
- **Rule that replaced it:** plan 1.1: a key's quota moves to the next key at once; a busy model moves to the next model at once.
- **New tests keeping the promise:** test_v1_9_0_7_decide_wiring.py.

<details><summary>Old tests</summary>

- `test_v1_9_0_6_walk_the_list.py::test_half_of_a_large_pool_refusing_moves_the_reply`
- `test_v1_9_0_6_walk_the_list.py::test_three_of_four_moves_and_timeouts_are_not_counted`

</details>

## DOOR (3)

- **What the old tests pinned:** the closed door resting the whole pool (`_kame_rest_pool_for_door`).
- **Rule that replaced it:** plan 1.1 model_busy: a closed door is the model's state (busy, probe schedule), no key rests.
- **New tests keeping the promise:** test_v1_9_0_7_decide_wiring.py, test_v1_9_0_7_kept_promises.py (neither journal is written inside the shared lock).

<details><summary>Old tests</summary>

- `test_v1_8_2_7_review.py::test_m3_a_closed_door_touches_no_ladder`
- `test_v1_8_2_7_review.py::test_n8_a_closed_door_is_kept_on_disk`
- `test_v1_9_0_6_concurrency.py::test_a1_the_journal_is_never_written_while_the_shared_lock_is_held`

</details>

## QUIET (29)

- **What the old tests pinned:** the 1.8.4.3 quiet guard's rescue legs (rescue 1 and 2, answer watch, the rows' rescued / rescues_asked).
- **Rule that replaced it:** plan 1.4 L7: the first leg to think is the provisional winner and closes the silent ones; quiet past its bound it is a dead connection (the next key at once); no rescue legs.
- **New tests keeping the promise:** test_v1_9_0_7_calls_every_leg.py (a thinking leg closes the silent one), test_v1_9_0_7_decide_wiring.py.

<details><summary>Old tests</summary>

- `test_v1_8_4_3_quiet_guard.py::test_635_a_cut_leg_that_had_worked_teaches_its_own_first_sign_uncensored`
- `test_v1_8_4_3_quiet_guard.py::test_635_a_rescue_leg_that_lost_is_never_noted_busy_by_a_later_cross_win`
- `test_v1_8_4_3_quiet_guard.py::test_a7_2_a_reply_that_thinks_once_and_hangs_is_rescued_on_another_key`
- `test_v1_8_4_3_quiet_guard.py::test_a7_3_when_the_quiet_leg_speaks_first_it_wins_and_the_rescue_is_cut_and_counted`
- `test_v1_8_4_3_quiet_guard.py::test_a7_4_a_rescue_that_fails_at_once_does_not_make_rescue_two_wait`
- `test_v1_8_4_3_quiet_guard.py::test_a7_4_with_never_switch_or_no_list_the_next_model_is_never_a_rescue`
- `test_v1_8_4_3_quiet_guard.py::test_a7_6_background_job_and_race_hop_have_no_watch`
- `test_v1_8_4_3_quiet_guard.py::test_a7_6_hedging_off_is_1842`
- `test_v1_8_4_3_quiet_guard.py::test_a7_7_the_start_probe_is_kept_across_a_rescues_claim_too`
- `test_v1_8_4_3_quiet_guard.py::test_a7_7_the_start_probe_is_kept_and_judged_across_a_provisional_claim`
- `test_v1_8_4_3_quiet_guard.py::test_a7_9_a_rescued_row_carries_what_the_user_first_saw_and_how_many_legs_were_asked`
- `test_v1_8_4_3_quiet_guard.py::test_a_provisional_that_fails_while_a_rescue_runs_leaves_the_rescue_running`
- `test_v1_8_4_3_quiet_guard.py::test_a_rescue_that_wins_by_the_next_model_counts_one_rescue_not_a_race`
- `test_v1_8_4_3_quiet_guard.py::test_r1_a_raced_in_leg_that_thinks_and_then_fails_does_not_end_the_reply_as_a_stop`
- `test_v1_8_4_3_quiet_guard.py::test_r2_a_provisional_that_fails_while_the_rescue_is_silent_raises_at_once`
- `test_v1_8_4_3_quiet_guard.py::test_r4_a_kept_probe_still_running_is_not_something_that_can_answer`
- `test_v1_8_4_3_quiet_guard.py::test_r4_a_kept_probe_that_fails_is_judged_once`
- `test_v1_8_4_3_quiet_guard.py::test_r5_when_the_home_model_said_busy_and_a_rescue_of_the_raced_in_leg_wins_the_window_opens`
- `test_v1_8_4_3_quiet_guard.py::test_r6_the_refusal_is_stamped_per_model`
- `test_v1_9_0_1_matrix.py::test_a11_1_a_stall_that_nothing_beside_it_answers_is_handed_to_the_next_free_model`
- `test_v1_9_0_1_matrix.py::test_a11_2_the_home_model_and_the_rescue_that_never_worked_are_left_alone_for_a_while`
- `test_v1_9_0_1_matrix.py::test_a11_3_the_event_says_what_happened`
- `test_v1_9_0_1_matrix.py::test_a11_4_with_no_later_model_the_reply_keeps_waiting`
- `test_v1_9_0_1_matrix.py::test_a11_6_a_rescue_that_answers_just_before_the_point_wins`
- `test_v1_9_0_1_matrix.py::test_a11_8_a_burst_or_a_background_job_is_not_handed_over`
- `test_v1_9_0_1_matrix.py::test_a12_1_one_key_no_list_the_same_key_is_asked_again`
- `test_v1_9_0_1_matrix.py::test_a12_2_four_keys_no_list_the_second_rescue_is_another_key_of_the_same_model`
- `test_v1_9_0_1_matrix.py::test_a12_4_one_key_and_a_list_the_same_key_then_the_next_model`
- `test_v1_9_0_1_matrix.py::test_a12_5_at_most_two_extra_requests_and_they_are_counted`

</details>

## HOP (3)

- **What the old tests pinned:** the fallback hop: a nested KAME call on a list model (`_KAME_FALLBACK_HOP` visited, bounds, hop rows).
- **Rule that replaced it:** plan 2.2 A3: each send is one request; a list model is asked through its own class's entry point, never a nested KAME call.
- **New tests keeping the promise:** test_v1_9_0_7_model_400_walk.py, test_v1_9_0_7_decide_wiring.py.

<details><summary>Old tests</summary>

- `test_v1_8_2_7_review.py::test_m1_a_fallback_call_is_bounded`
- `test_v1_9_0_3_words.py::test_never_and_ignore_my_list_refuse_the_only_hop_a_background_job_has`
- `test_v1_9_0_6_concurrency.py::test_a2_two_interleaved_conversations_keep_their_own_walk_chat_line_and_hop`

</details>

## COPY (3)

- **What the old tests pinned:** many copies of ONE conversation sent at the same instant.
- **Rule that replaced it:** plan 1.2 / 1.4 L5: copies of one conversation on one domain leave MIN_COPY_GAP_S (2 s) apart (Google's identical-payload limit).
- **New tests keeping the promise:** test_v1_9_0_7_kept_promises.py (twelve conversations at once never wait; copies of one are spaced).

<details><summary>Old tests</summary>

- `test_v1_9_0_6_concurrency.py::test_a1_twelve_contexts_all_answer_and_nobody_waits_for_anybody`
- `test_v1_9_0_6_concurrency.py::test_a1_twelve_contexts_with_the_host_rate_limiter_active`
- `test_v1_0_4.py (script) check "C3 rotation after a 429 is effectively instant (no inherited retry delay)"`

</details>

## DAY (1)

- **What the old tests pinned:** the 1.9.0.5 re-test of keys resting on a daily label, and its chat notice.
- **Rule that replaced it:** plan 1.1 day_spent: the key skips every model of its bucket until the bucket's reset (P1: a fast re-ask after a daily 429 answered no more often than one 60 s later).
- **New tests keeping the promise:** test_v1_9_0_7_decide_wiring.py (a daily 429 moves the key; the bucket stays spent), test_v1_9_0_7_kept_promises.py (a spent day waits to the reset with the line on).

<details><summary>Old tests</summary>

- `test_v1_9_0_6_never_stop.py::test_a3_two_hours_with_every_key_resting_keeps_waiting_and_keeps_the_chat_line`

</details>

## AUXWALK (5)

- **What the old tests pinned:** a background job going down the list after its stop, 1.8.2.9's 20 s clock for busy background jobs, and the request counts of its budget against the unbudgeted 1.8.2.8 walk.
- **Rule that replaced it:** plan H10 / 2.2 A5: compression never changes model; a cosmetic job keeps off the chat's buckets; an important one uses a chat bucket only with half its day; busy answers still cost an important job no request.
- **New tests keeping the promise:** test_v1_9_0_7_aux_buckets.py.

<details><summary>Old tests</summary>

- `test_v1_8_2_9_aux_budget.py::test_a_compression_on_a_busy_model_waits_on_the_probe_clock_and_stops_within_five_minutes`
- `test_v1_8_2_9_aux_budget.py::test_a_compression_that_stops_goes_down_the_list_once_and_the_summary_comes_from_it`
- `test_v1_8_2_9_review_fixes.py::test_h1_a_storm_longer_than_the_budget_stops_the_job_without_a_memo`
- `test_v1_8_2_9_review_fixes.py::test_h1_busy_answers_do_not_count_toward_the_six_request_cap`
- `test_v1_8_2_9_review_fixes.py::test_n6_an_endless_short_rest_storm_stops_at_its_time_bound_and_sends_no_more_than_1_8_2_8`

</details>

## PARITY (3)

- **What the old tests pinned:** the parity tool's rows for constants deleted with the 1.8.x carousel in both ports (slow bound, first-token wait, widen) and its count of at least 50 rows.
- **Rule that replaced it:** plan 2.2 A8: parity_check compares the files both ports share byte for byte (kame_decide.py, both word fixtures) and the constants both ports still have.
- **New tests keeping the promise:** test_v1_9_0_7_parity_check.py (clean, three shared files, a changed constant, a renamed one and a changed core are found).

<details><summary>Old tests</summary>

- `test_v1_8_3_1_parity_check.py::test_a_changed_or_renamed_constant_is_found`
- `test_v1_8_3_1_parity_check.py::test_the_constants_the_plan_names_are_in_the_list`
- `test_v1_8_3_1_parity_check.py::test_the_two_ports_are_the_same_except_what_is_written`

</details>

## SOURCE (3)

- **What the old tests pinned:** the source text of the deleted carousel (strings, call-site counts).
- **Rule that replaced it:** plan 2.2 A3: the walk replaces it; its behaviour is tested, not its text.
- **New tests keeping the promise:** test_v1_9_0_7_decide_wiring.py, test_v1_9_0_7_kept_promises.py (every surfaced event carries the provider's words and the error class).

<details><summary>Old tests</summary>

- `test_v1_9_0_3_surfaced.py::test_every_surfaced_event_in_the_engine_carries_the_text_and_the_class`
- `test_v1_8_1_0.py (script) check "the production loop hands the attempt's duration in"`
- `test_v1_2_0.py (script) check "F4 stop / nudge during the sleep closes it as 'stopped'"`

</details>

## GAP_NEXT_MODEL (2)

- **What the old tests pinned:** the 1.9.0.6-shaped copy gap: after a fast failure on the main (our own read timeout) the main's next key rather than the next model, and the circle wait's "every key ... is resting" line said in the idle time between two models (the list's last model asked at 8 s in an all-503 storm).
- **Rule that replaced it:** decisions/0003: two copies of one call's request on one model leave MIN_COPY_GAP_S apart and another model leaves at once (never idle, P2); every model is asked by 4 s, the line says the reply waits on the model and which model is asking, and a Stop still gives the line back (1.8.2.9 M1); a 429 is not a copy and still retries alone.
- **New tests keeping the promise:** test_v1_9_0_7_storm_hops.py; the shared core's hermes/tests/test_1_9_0_7_fast_failure_hop.py.

<details><summary>Old tests</summary>

- `test_v1_8_2_9_review_fixes.py::test_m1_a_stop_in_the_middle_of_the_circle_wait_gives_the_heading_back`
- `test_v1_8_4_3_busy_cross.py::test_4_a_failure_that_is_not_busy_does_not_race_the_retry[our own timeout]` (the `throttled` parameter still runs)

</details>

## SPEED_WORDS (16)

- **What the old tests pinned:** 2026-12-06: the Speed words computed from `hedge_budget_pct` ("Balanced · up to 1.1x", "Faster · up to 1.3x", "at most about 10% / 30% more requests"), a Faster that races sooner and steps back for 10 minutes after a quota refusal, and the cost line that compared backups with what Speed allows ("Speed allows about +10%", orange over 1.5x the cap).
- **Rule that replaced it:** since 1.9.0.7 nothing reads the budget: the decision core keeps its charged late-reply legs within a tenth of a model's requests (L6) and also sends speed, stall and probe legs, and one rule sets when a late reply is raced for Balanced and Faster alike; the words say what each mode does (Hermes' words) and the counter shows the extra requests really sent beside replies. The same group in Hermes: `hermes/tests/RETIRED_1_9_0_7.md`, SPEED_WORDS.
- **New tests keeping the promise:** test_v1_9_0_7_speed_words.py; test_v1_8_3_0_settings_words.py::test_the_choice_words_are_hermes_words.
- **Changed in place, not retired** (the subject still holds; only a sentence the Hermes words changed, the input untouched, a dated comment at the line): `test_v1_8_3_0_settings_words.py::test_the_panel_report_carries_everything_the_hermes_row_shows` (`hedge_max_legs` "when", now read from the Hermes fixture), `test_v1_8_4_3_quiet_guard.py::test_a2_the_setting_is_in_the_table_with_its_environment_name_and_range` ("your next model first"), `test_v1_8_3_0_overview.py::test_the_third_sentence_about_switching_is_the_hermes_sentence_with_the_host_named` (a set time works as Automatic), `test_v1_8_3_0_overview.py::test_the_fallback_list_is_shown_inside_its_shelf_with_how_each_model_is_doing` and `test_v1_8_3_0_fallback_tab.py::test_the_intro_names_the_main_model_rule_and_the_old_wording_is_gone` (background jobs walk the list), as Hermes' `tests/ui_1903.mjs`.

<details><summary>Old tests</summary>

- `test_v1_8_2_9_faster_mode.py::test_a_daily_quota_refusal_on_the_main_leg_steps_faster_back`
- `test_v1_8_2_9_page_store.py::test_the_speed_buttons_say_what_each_costs_and_the_sentence_follows_the_choice`
- `test_v1_8_2_9_settings_groups.py::test_speed_words_carry_what_each_choice_costs`
- `test_v1_8_2_9_speed_words.py::test_the_labels_at_the_default_budget`
- `test_v1_8_2_9_speed_words.py::test_the_labels_follow_the_budget`
- `test_v1_8_2_9_speed_words.py::test_the_labels_without_a_budget_use_the_default`
- `test_v1_8_2_9_speed_words.py::test_one_sentence_per_speed_choice_as_hermes_says_it`
- `test_v1_8_2_9_speed_words.py::test_the_footnote_is_hermes_footnote`
- `test_v1_8_2_9_speed_words.py::test_the_settings_page_has_the_three_labels_and_equals_a_fresh_run`
- `test_v1_8_2_9_speed_words.py::test_the_status_api_serves_the_live_labels`
- `test_v1_8_2_9_view_logic.py::test_the_speed_cost_line_says_what_was_spent_against_what_may_be`
- `test_v1_8_4_3_quiet_guard.py::test_a5_the_cost_line_says_how_many_extra_requests_re_asked_a_stalled_reply`
- `test_v1_9_0_3_speed_cost.py::test_the_owners_numbers_are_not_over_the_cap_and_name_what_speed_does_not_limit`
- `test_v1_9_0_3_speed_cost.py::test_a_case_over_the_cap_is_marked_over`
- `test_v1_9_0_3_speed_cost.py::test_the_rescues_have_their_own_neutral_sentence_and_the_won_ones_are_told`
- `test_v1_9_0_3_speed_cost.py::test_no_replies_this_hour_says_what_speed_allows_in_backup_requests`

</details>

## Not retired (reported in the build report)

- `test_v1_9_0_6_never_stop.py::test_a3_a_storm_never_reaches_the_host_and_the_reply_comes_when_a_model_returns[list-one-provider list-silent past the slow bound]` fails: every request of every model is silent for 30 s and then dies (a stand-in host timeout). The plan makes that a key-level `dead_connection` (the model stays ok, R1 keeps it first) and L5 allows a leg on the same domain only under two copies of the call in 60 s, which the lead's own retries (one every 30 s) always fill; the list model that came back at 60 s is never asked on a one-provider list. A plan question, not a retirement.
