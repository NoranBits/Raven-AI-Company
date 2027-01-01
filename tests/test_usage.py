import json
import subprocess
import sys
import unittest
from raven_telemetry.usage import Scope,normalize,codex_token_window
from raven_telemetry.summary import summarize
from raven_memory.usage import aggregate,cost_per_accepted,usage_packets

S=Scope("proj","rev","run","task","session","stream",model="actual-model")

class UsageTests(unittest.TestCase):
    def test_g0_baseline_delta_and_missing_usage(self):
        baseline_payload={"type":"usage_metrics_snapshot","baseline":True,"data":{
            "totalNanoAiu":2000000,"modelMetrics":{"actual-model":{"usage":{
                "inputTokens":1000,"outputTokens":100,"cacheReadTokens":800},"totalNanoAiu":2000000}}}}
        baseline=normalize("copilot",baseline_payload,S,"baseline-1")
        call=normalize("copilot",{"type":"assistant.usage","data":{
            "model":"actual-model","apiCallId":"call-1","inputTokens":10,"outputTokens":4,
            "cacheReadTokens":8,"cost":1}},S,"call-1")
        missing=normalize("copilot",{"type":"assistant.usage","data":{
            "model":"actual-model","apiCallId":"call-missing"}},S,"call-missing")[0]
        report=summarize(baseline+call+[missing])
        self.assertEqual(report["deduplicated_events"],4)
        self.assertEqual(report["g0_baseline"][0]["event_kind"],"g0_baseline_snapshot")
        self.assertEqual(report["incremental_groups"][0]["tokens"]["input"]["known_sum"],10)
        self.assertTrue(any(r["tokens"]["input"] is None for r in [missing]))

    def test_g0_baseline_duplicate_and_restart(self):
        payload={"type":"usage_metrics_snapshot","baseline":True,"data":{
            "totalNanoAiu":2000000,"modelMetrics":{"actual-model":{"usage":{
                "inputTokens":100,"outputTokens":20},"totalNanoAiu":2000000}}}}
        first=normalize("copilot",payload,S,"baseline-1")
        replay=normalize("copilot",payload,S,"baseline-1")
        report=summarize(first+replay)
        self.assertEqual(report["deduplicated_events"],2)
        self.assertEqual(len(report["g0_baseline"]),2)
        self.assertEqual(report["latest_session_snapshots"],report["g0_baseline"])

    def test_raven_g0_span(self):
        a=normalize("raven",{"type":"g0_span","id":"g0-1","operation":"inventory","status":"OK",
            "started_at_utc":"2026-12-25T00:49:55Z","ended_at_utc":"2026-12-25T00:50:00Z",
            "duration_ns":123456789},S,"1")[0]
        self.assertEqual(a["event_kind"],"g0_span")
        self.assertEqual(a["accounting_scope"],"bootstrap_span")
        self.assertEqual(a["span"]["operation"],"inventory")
        self.assertEqual(a["span"]["duration_ns"],123456789)
        self.assertIsNone(a["tokens"]["input"])
        self.assertFalse(a["model_call_by_logger"])

    def test_raven_g0_span_unknown_and_boundary(self):
        zero=normalize("raven",{"type":"g0_span","operation":"inventory","status":"UNKNOWN",
            "duration_ns":0},S,"2")[0]
        missing=normalize("raven",{"type":"g0_span","operation":"inventory","status":"BLOCKED",
            "duration_ns":-1},S,"3")[0]
        self.assertEqual(zero["span"]["duration_ns"],0)
        self.assertEqual(zero["span"]["status"],"UNKNOWN")
        self.assertIsNone(missing["span"]["duration_ns"])
        self.assertEqual(missing["span"]["status"],"BLOCKED")

    def test_codex(self):
        event={"type":"turn.completed","usage":{"input_tokens":100,"cached_input_tokens":20,"output_tokens":25},"text":"private prompt"}
        a=normalize("codex",event,S,"1")[0]
        self.assertEqual(a["tokens"]["input"],100)
        self.assertEqual(a["tokens"]["cache_read"],20)
        self.assertEqual(a["tokens"]["input_basis"],"inclusive_of_cached_input")
        self.assertNotIn("private prompt",json.dumps(a))
        self.assertIsNone(a["cost"]["value"])
        self.assertEqual(a["record_id"],normalize("codex",event,S,"1")[0]["record_id"])

    def test_codex_desktop_cumulative_window_is_task_scoped_and_replayable(self):
        start={"type":"event_msg","timestamp":"2026-12-26T12:36:34.000Z","payload":{
            "type":"token_count","turn_id":"turn-12","task_id":"task-12",
            "session_id":"session","stream_id":"stream",
            "info":{"total_token_usage":{"input_tokens":1000,"cached_input_tokens":900,
                "output_tokens":25,"reasoning_output_tokens":5}}}}
        end={"type":"event_msg","timestamp":"2026-12-26T12:45:32.012Z","payload":{
            "type":"token_count","turn_id":"turn-12","task_id":"task-12",
            "session_id":"session","stream_id":"stream",
            "info":{"total_token_usage":{"input_tokens":5729628,"cached_input_tokens":5507648,
                "output_tokens":25706,"reasoning_output_tokens":17138}}}}
        scope=Scope("proj","rev","run","task-12","session","stream",
                    model="gpt-6-luna")
        record=codex_token_window(start,end,scope,turn_id="turn-12",reasoning_effort="low")
        replay=codex_token_window(start,end,scope,turn_id="turn-12",reasoning_effort="low")
        self.assertEqual(record["record_id"],replay["record_id"])
        self.assertEqual(record["accounting_scope"],"turn_token_usage")
        self.assertEqual(record["event_kind"],"turn_usage_delta")
        self.assertEqual(record["tokens"]["input"],5728628)
        self.assertEqual(record["tokens"]["cache_read"],5506748)
        self.assertEqual(record["tokens"]["output"],25681)
        self.assertEqual(record["tokens"]["reasoning"],17133)
        self.assertIsNone(record["tokens"]["cache_write"])
        self.assertEqual(record["tokens"]["input"]-record["tokens"]["cache_read"],221880)
        self.assertEqual(record["host_event"]["duration_ms"],538012)
        self.assertEqual(record["host_event"]["reasoning_effort"],"low")
        self.assertEqual(record["cost"],{"unit":None,"value":None,"basis":"not_reported"})
        self.assertNotIn("credit",json.dumps(record).lower())
        rollup=aggregate([record,replay])["codex/gpt-6-luna"]
        self.assertEqual(rollup["events"],1)
        self.assertEqual(rollup["tokens"]["input"]["known_sum"],5728628)
        self.assertEqual(rollup["tokens"]["reasoning"]["known_sum"],17133)
        self.assertEqual(rollup["cost_nano_aiu"],{"known_sum":None,"unknown_count":1})
        packets=usage_packets([record,replay],project="proj",run_id="run",revision="rev")
        self.assertEqual(len(packets),1)

    def test_codex_desktop_counter_reset_or_missing_stays_unknown(self):
        def event(turn, task, values):
            return {"type":"token_count","turn_id":turn,"task_id":task,
                    "session_id":S.session_id,"stream_id":S.stream_id,
                    "info":{"total_token_usage":values}}
        before={"input_tokens":20,"cached_input_tokens":10,"output_tokens":8,
                "reasoning_output_tokens":3}
        after={"input_tokens":10,"cached_input_tokens":5,"output_tokens":4,
               "reasoning_output_tokens":1}
        reset=codex_token_window(event("t","task",before),event("t","task",after),
                                 S,turn_id="t")
        self.assertEqual(reset["outcome"],"counter_reset")
        self.assertTrue(all(reset["tokens"][key] is None for key in
                            ("input","cache_read","output","reasoning","cache_write")))
        incomplete=codex_token_window(event("t","task",before),
            event("t","task",{"input_tokens":25,"cached_input_tokens":12,"output_tokens":9}),
            S,turn_id="t")
        self.assertEqual(incomplete["outcome"],"counter_missing")
        self.assertIsNone(incomplete["tokens"]["input"])
        with self.assertRaisesRegex(ValueError,"task_id"):
            codex_token_window(event("t","other",before),event("t","other",before),S,turn_id="t")
        with self.assertRaisesRegex(ValueError,"turn_id"):
            codex_token_window(event("t1","task",before),event("t2","task",before),S,turn_id="t1")
        unscoped=event("t","task",before)
        del unscoped["stream_id"]
        with self.assertRaisesRegex(ValueError,"stream_id is required"):
            codex_token_window(unscoped,event("t","task",before),S,turn_id="t")

    def test_codex_desktop_and_exec_same_turn_are_deduplicated(self):
        scope=Scope("proj","rev","run","task","session","stream",model="model-a")
        start={"type":"token_count","turn_id":"turn-a","task_id":"task",
               "session_id":"session","stream_id":"stream",
               "info":{"total_token_usage":{"input_tokens":100,"cached_input_tokens":50,
                   "output_tokens":20,"reasoning_output_tokens":10}}}
        end={"type":"token_count","turn_id":"turn-a","task_id":"task",
             "session_id":"session","stream_id":"stream",
             "info":{"total_token_usage":{"input_tokens":110,"cached_input_tokens":55,
                 "output_tokens":24,"reasoning_output_tokens":12}}}
        desktop=codex_token_window(start,end,scope,turn_id="turn-a")
        codex_exec=normalize("codex",{"type":"turn.completed","turn_id":"turn-a",
            "usage":{"input_tokens":10,"cached_input_tokens":5,"output_tokens":4,
                     "reasoning_output_tokens":2}},scope,"exec-event-a")[0]
        self.assertEqual(codex_exec["host_event"]["turn_id"],"turn-a")
        report=aggregate([desktop,codex_exec,desktop])
        usage=report["codex/model-a"]
        self.assertEqual(usage["events"],1)
        self.assertEqual(usage["tokens"]["input"]["known_sum"],10)
        self.assertEqual(report["_overlap"]["status"],"DEDUPLICATED")
        self.assertEqual(len(usage_packets([desktop,codex_exec],project="proj",run_id="run",
                                           revision="rev")),2)

    def test_codex_overlap_disjoint_turns_add_but_mismatch_or_missing_id_is_unknown(self):
        scope=Scope("proj","rev","run","task","session","stream",model="model-a")
        def desktop(turn_id, value):
            def event(count):
                return {"type":"token_count","turn_id":turn_id,"task_id":"task",
                    "session_id":"session","stream_id":"stream",
                    "info":{"total_token_usage":{"input_tokens":count,"cached_input_tokens":0,
                        "output_tokens":0,"reasoning_output_tokens":0}}}
            return codex_token_window(event(0),event(value),scope,turn_id=turn_id)
        def exec_turn(turn_id, value):
            payload={"type":"turn.completed","usage":{"input_tokens":value,"output_tokens":0}}
            if turn_id is not None:
                payload["turn_id"]=turn_id
            return normalize("codex",payload,scope,"exec-"+str(turn_id or "missing"))[0]

        disjoint=aggregate([desktop("turn-a",10),exec_turn("turn-b",20)])
        self.assertEqual(disjoint["codex/model-a"]["tokens"]["input"]["known_sum"],30)
        self.assertNotIn("_overlap",disjoint)

        mismatch=aggregate([desktop("turn-a",10),exec_turn("turn-a",11)])
        self.assertEqual(mismatch["_overlap"]["status"],"UNKNOWN")
        self.assertEqual(mismatch["_overlap"]["conflicts"][0]["reason"],"same_turn_records_differ")
        self.assertEqual(cost_per_accepted([desktop("turn-a",10),exec_turn("turn-a",11)],1)
                         ["nano_aiu_per_accepted"],"UNKNOWN")

        ambiguous=aggregate([desktop("turn-a",10),exec_turn(None,10)])
        self.assertEqual(ambiguous["_overlap"]["status"],"UNKNOWN")
        self.assertEqual(ambiguous["_overlap"]["conflicts"][0]["reason"],
                         "missing_turn_id_across_mixed_sources")

    def test_unknown_usage_is_null(self):
        a=normalize("codex",{"type":"turn.failed"},S,"1")[0]
        self.assertIsNone(a["tokens"]["input"])
        self.assertEqual(a["outcome"],"failed")

    def test_copilot_multiplier_not_credits(self):
        a=normalize("copilot",{"type":"assistant.usage","data":{"model":"x","inputTokens":100,
                    "outputTokens":40,"cost":3,"apiCallId":"request-1"}},S,"1")[0]
        self.assertEqual(a["cost"]["unit"],"premium_request_multiplier")
        self.assertEqual(a["model_id"],"x")
        self.assertEqual(a["accounting_scope"],"call")

    def test_copilot_snapshot_not_increment(self):
        records=normalize("copilot",{"type":"usage_metrics_snapshot","data":{"totalNanoAiu":2000000,
            "modelMetrics":{"m":{"usage":{"inputTokens":100,"outputTokens":2},"totalNanoAiu":2000000}}}},S,"1")
        self.assertEqual(len(records),2)
        self.assertTrue(all(r["accounting_scope"]=="session_snapshot" for r in records))
        self.assertEqual(records[0]["cost"]["unit"],"nano_aiu")

    def test_claude_cumulative_model_breakdown(self):
        records=normalize("claude",{"type":"result","total_cost_usd":.03,
            "modelUsage":{"m":{"inputTokens":15,"outputTokens":8,"cacheReadInputTokens":30,"cacheCreationInputTokens":2,"costUSD":.03}},
            "result":"private"},S,"1")
        self.assertEqual(records[1]["tokens"]["input_basis"],"uncached_input_only")
        self.assertEqual(records[1]["tokens"]["cache_read"],30)
        self.assertEqual(records[0]["cost"]["basis"],"sdk_estimate_not_invoice")
        self.assertNotIn("private",json.dumps(records))

    def test_cli_and_model_missing(self):
        feed='{"type":"turn.completed","usage":{"input_tokens":0,"output_tokens":5}}\n'
        cmd=[sys.executable,"-m","raven_telemetry.usage","--provider","codex",
             "--project","p","--revision","r","--run-id","run","--task-id","t","--session-id","s","--stream-id","stream"]
        output=json.loads(subprocess.check_output(cmd,input=feed,text=True))
        self.assertEqual(output["tokens"]["input"],0)
        self.assertIsNone(output["model_id"])
        self.assertFalse(output["model_call_by_logger"])

    def test_summary_separates_and_deduplicates(self):
        codex=normalize("codex",{"type":"turn.completed","usage":{"input_tokens":9}},S,"1")
        claude1=normalize("claude",{"type":"result","total_cost_usd":.03},S,"1")
        claude2=normalize("claude",{"type":"result","total_cost_usd":.05},S,"2")
        report=summarize(codex+codex+claude1+claude2)
        self.assertEqual(report["deduplicated_events"],3)
        self.assertEqual(report["incremental_groups"][0]["tokens"]["input"]["known_sum"],9)
        self.assertEqual(report["incremental_groups"][0]["tokens"]["output"]["unknown_count"],1)
        self.assertEqual(report["latest_session_snapshots"][0]["cost"]["value"],.05)

    def test_invalid_numeric(self):
        r=normalize("codex",{"type":"turn.completed","usage":{"input_tokens":-2,"output_tokens":True}},S,"1")[0]
        self.assertIsNone(r["tokens"]["input"])
        self.assertIsNone(r["tokens"]["output"])

if __name__=="__main__": unittest.main()
