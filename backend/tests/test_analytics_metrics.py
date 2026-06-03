from datetime import datetime, timedelta
import unittest
from zoneinfo import ZoneInfo

from src.analytics.metrics import compute_cora_analytics


class AnalyticsMetricsTest(unittest.TestCase):
    def test_computes_cora_firestore_metrics_for_namespace_only(self):
        now = datetime(2026, 6, 2, 16, 30, tzinfo=ZoneInfo("America/Sao_Paulo"))
        created_at = now - timedelta(hours=2)

        users = [
            {"id": "u1", "email": "um@example.com", "display_name": "Usuario Um"},
            {"id": "u2", "email": "dois@example.com"},
        ]
        conversations = [
            {
                "id": "cora-1",
                "uid": "u1",
                "assistant_slug": "cora",
                "knowledge_namespace": "notas_conflito_interesse",
            },
            {
                "id": "lara-1",
                "uid": "u2",
                "assistant_slug": "lara",
                "knowledge_namespace": "notas",
            },
        ]
        messages = [
            {
                "id": "m1",
                "uid": "u1",
                "conversation_id": "cora-1",
                "role": "user",
                "content": "O que diz a nota 2/2022?",
                "created_at": created_at,
                "status": "saved",
            },
            {
                "id": "m2",
                "uid": "u1",
                "conversation_id": "cora-1",
                "role": "assistant",
                "content": "Resposta",
                "created_at": created_at + timedelta(seconds=12),
                "status": "saved",
                "metadata": {
                    "duracao": 10.0,
                    "analytics": {
                        "pinecone_seconds": 1.2,
                        "llm_seconds": 8.1,
                        "total_seconds": 10.0,
                    },
                },
            },
            {
                "id": "m3",
                "uid": "u2",
                "conversation_id": "lara-1",
                "role": "user",
                "content": "Mensagem fora do CORA",
                "created_at": created_at,
                "status": "saved",
            },
        ]

        analytics = compute_cora_analytics(users, conversations, messages, now=now)

        self.assertEqual(analytics["assistant"]["namespace"], "notas_conflito_interesse")
        self.assertEqual(analytics["totals"]["queries"], 1)
        self.assertEqual(analytics["totals"]["users"], 1)
        self.assertEqual(analytics["totals"]["conversations"], 1)
        self.assertEqual(analytics["totals"]["success_rate"], 100.0)
        self.assertEqual(analytics["response_times"]["total_avg"], 10.0)
        self.assertEqual(analytics["response_times"]["pinecone_avg"], 1.2)
        self.assertEqual(analytics["response_times"]["llm_avg"], 8.1)
        active_day = next(day for day in analytics["daily_volume"] if day["count"] == 1)
        self.assertEqual(active_day["users_total"], 1)
        self.assertEqual(active_day["users"][0]["label"], "Usuario Um (um@example.com)")
        self.assertEqual(active_day["queries_total"], 1)
        self.assertEqual(active_day["queries"][0]["question"], "O que diz a nota 2/2022?")

    def test_recurring_questions_require_repetition(self):
        now = datetime(2026, 6, 2, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
        conversations = [
            {
                "id": "cora-1",
                "uid": "u1",
                "assistant_slug": "cora",
                "knowledge_namespace": "notas_conflito_interesse",
            }
        ]
        messages = [
            {
                "id": "m1",
                "uid": "u1",
                "conversation_id": "cora-1",
                "role": "user",
                "content": "A nota autoriza a atividade?",
                "created_at": now,
            },
            {
                "id": "m2",
                "uid": "u1",
                "conversation_id": "cora-1",
                "role": "user",
                "content": "A nota autoriza a atividade",
                "created_at": now,
            },
            {
                "id": "m3",
                "uid": "u1",
                "conversation_id": "cora-1",
                "role": "user",
                "content": "Pergunta unica",
                "created_at": now,
            },
        ]

        analytics = compute_cora_analytics([], conversations, messages, now=now)

        self.assertEqual(len(analytics["recurring_questions"]), 1)
        self.assertEqual(analytics["recurring_questions"][0]["count"], 2)


if __name__ == "__main__":
    unittest.main()
