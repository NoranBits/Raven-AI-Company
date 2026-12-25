import json
import subprocess
import sys
import unittest
from raven_telemetry.usage import Scope,normalize
from raven_telemetry.summary import summarize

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
