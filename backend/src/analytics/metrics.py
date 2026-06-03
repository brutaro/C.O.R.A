from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterable, List, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


ASSISTANT_SLUG = "cora"
KNOWLEDGE_NAMESPACE = "notas_conflito_interesse"
DEFAULT_TIMEZONE = "America/Sao_Paulo"


def _get_timezone(timezone_name: str):
    try:
        return ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        return timezone.utc


def _coerce_datetime(value: Any, timezone_name: str = DEFAULT_TIMEZONE) -> Optional[datetime]:
    if not value:
        return None

    target_tz = _get_timezone(timezone_name)

    if isinstance(value, datetime):
        date_value = value
    elif hasattr(value, "to_datetime"):
        date_value = value.to_datetime()
    elif isinstance(value, str):
        try:
            date_value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None

    if date_value.tzinfo is None:
        date_value = date_value.replace(tzinfo=timezone.utc)

    return date_value.astimezone(target_tz)


def _to_float(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None

    try:
        number = float(value)
    except (TypeError, ValueError):
        return None

    if not math.isfinite(number):
        return None

    return max(number, 0.0)


def _average(values: Iterable[float]) -> Optional[float]:
    clean_values = list(values)
    if not clean_values:
        return None
    return sum(clean_values) / len(clean_values)


def _percentile(values: Iterable[float], percentile: int = 95) -> Optional[float]:
    clean_values = sorted(values)
    if not clean_values:
        return None

    index = max(0, math.ceil((percentile / 100) * len(clean_values)) - 1)
    return clean_values[min(index, len(clean_values) - 1)]


def _round_or_none(value: Optional[float], digits: int = 2) -> Optional[float]:
    if value is None:
        return None
    return round(value, digits)


def _normalize_question(question: str) -> str:
    normalized = re.sub(r"\s+", " ", (question or "").strip()).casefold()
    normalized = re.sub(r"[?!.;:]+$", "", normalized).strip()
    return normalized


def _display_question(question: str) -> str:
    normalized = re.sub(r"\s+", " ", (question or "").strip())
    return normalized[:220]


def _short_uid(uid: str) -> str:
    if not uid:
        return "usuario nao identificado"
    return uid if len(uid) <= 12 else f"{uid[:8]}..."


def _user_label(user: Optional[Dict[str, Any]], uid: str) -> str:
    if not user:
        return _short_uid(uid)

    display_name = (user.get("display_name") or user.get("name") or "").strip()
    email = (user.get("email") or "").strip()

    if display_name and email and display_name.casefold() != email.casefold():
        return f"{display_name} ({email})"
    return display_name or email or _short_uid(uid)


def _message_timestamp(message: Dict[str, Any], timezone_name: str) -> Optional[datetime]:
    return _coerce_datetime(message.get("created_at") or message.get("timestamp"), timezone_name)


def _extract_timing(message: Dict[str, Any], key: str) -> Optional[float]:
    metadata = message.get("metadata") or {}
    analytics = metadata.get("analytics") or {}

    aliases = {
        "total": [
            analytics.get("total_seconds"),
            metadata.get("duracao"),
            metadata.get("duration"),
            metadata.get("processing_time"),
        ],
        "pinecone": [
            analytics.get("pinecone_seconds"),
            metadata.get("pinecone_seconds"),
            metadata.get("retrieval_duration"),
        ],
        "llm": [
            analytics.get("llm_seconds"),
            metadata.get("llm_seconds"),
            metadata.get("generation_duration"),
        ],
    }

    for value in aliases.get(key, []):
        parsed = _to_float(value)
        if parsed is not None:
            return parsed

    return None


def compute_cora_analytics(
    users: List[Dict[str, Any]],
    conversations: List[Dict[str, Any]],
    messages: List[Dict[str, Any]],
    *,
    now: Optional[datetime] = None,
    period_days: int = 14,
    timezone_name: str = DEFAULT_TIMEZONE,
) -> Dict[str, Any]:
    period_days = max(1, int(period_days or 14))
    target_tz = _get_timezone(timezone_name)

    current_time = now or datetime.now(target_tz)
    if current_time.tzinfo is None:
        current_time = current_time.replace(tzinfo=target_tz)
    current_time = current_time.astimezone(target_tz)
    period_start = current_time - timedelta(days=period_days - 1)
    period_start = period_start.replace(hour=0, minute=0, second=0, microsecond=0)

    cora_conversations = [
        conversation for conversation in conversations
        if conversation.get("assistant_slug") == ASSISTANT_SLUG
        and conversation.get("knowledge_namespace") == KNOWLEDGE_NAMESPACE
    ]
    cora_conversation_ids = {conversation.get("id") for conversation in cora_conversations}
    users_by_uid = {
        (user.get("uid") or user.get("id")): user
        for user in users
        if user.get("uid") or user.get("id")
    }

    timestamped_messages = []
    messages_without_timestamp = 0
    for message in messages:
        if message.get("conversation_id") not in cora_conversation_ids:
            continue

        created_at = _message_timestamp(message, timezone_name)
        if not created_at:
            messages_without_timestamp += 1
            continue

        if period_start <= created_at <= current_time:
            timestamped_messages.append({**message, "_created_at": created_at})

    user_messages = [
        message for message in timestamped_messages
        if message.get("role") == "user" and (message.get("content") or "").strip()
    ]
    assistant_messages = [
        message for message in timestamped_messages
        if message.get("role") == "assistant"
    ]

    active_conversation_ids = {
        message.get("conversation_id") for message in timestamped_messages
        if message.get("conversation_id")
    }
    active_user_ids = {
        message.get("uid") for message in user_messages
        if message.get("uid")
    }

    successful_responses = [
        message for message in assistant_messages
        if message.get("status", "saved") != "error"
    ]
    failed_responses = [
        message for message in assistant_messages
        if message.get("status") == "error"
    ]
    denominator = max(len(user_messages), len(assistant_messages), 1)
    success_rate = (len(successful_responses) / denominator) * 100

    total_durations = [
        timing for timing in (_extract_timing(message, "total") for message in assistant_messages)
        if timing is not None
    ]
    pinecone_durations = [
        timing for timing in (_extract_timing(message, "pinecone") for message in assistant_messages)
        if timing is not None
    ]
    llm_durations = [
        timing for timing in (_extract_timing(message, "llm") for message in assistant_messages)
        if timing is not None
    ]

    hourly_counts = Counter(message["_created_at"].hour for message in user_messages)
    peak_hour = 0
    peak_count = 0
    if hourly_counts:
        peak_hour, peak_count = max(hourly_counts.items(), key=lambda item: (item[1], -item[0]))

    daily_counts = Counter(message["_created_at"].date().isoformat() for message in user_messages)
    daily_user_counts: Dict[str, Counter[str]] = defaultdict(Counter)
    daily_queries: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    for message in user_messages:
        day_key = message["_created_at"].date().isoformat()
        uid = message.get("uid") or ""
        daily_user_counts[day_key][uid] += 1
        daily_queries[day_key].append(
            {
                "time": message["_created_at"].strftime("%H:%M"),
                "user_label": _user_label(users_by_uid.get(uid), uid),
                "question": _display_question(message.get("content") or ""),
                "conversation_id": message.get("conversation_id") or "",
            }
        )

    daily_volume = []
    for offset in range(period_days):
        day = period_start + timedelta(days=offset)
        day_key = day.date().isoformat()
        users_for_day = [
            {
                "uid": uid,
                "label": _user_label(users_by_uid.get(uid), uid),
                "count": count,
            }
            for uid, count in daily_user_counts.get(day_key, Counter()).most_common(8)
        ]
        queries_for_day = sorted(
            daily_queries.get(day_key, []),
            key=lambda query: query["time"],
            reverse=True,
        )[:8]
        daily_volume.append(
            {
                "date": day_key,
                "label": day.strftime("%d/%m"),
                "count": daily_counts.get(day_key, 0),
                "users_total": len(daily_user_counts.get(day_key, {})),
                "users": users_for_day,
                "queries_total": len(daily_queries.get(day_key, [])),
                "queries": queries_for_day,
            }
        )

    hourly_usage = [
        {
            "hour": hour,
            "label": f"{hour:02d}:00",
            "count": hourly_counts.get(hour, 0),
        }
        for hour in range(24)
    ]

    question_counts: Counter[str] = Counter()
    question_examples: Dict[str, str] = {}
    for message in user_messages:
        content = message.get("content") or ""
        normalized = _normalize_question(content)
        if not normalized:
            continue

        question_counts[normalized] += 1
        question_examples.setdefault(normalized, _display_question(content))

    recurring_questions = [
        {
            "question": question_examples[normalized],
            "count": count,
            "share": round((count / max(len(user_messages), 1)) * 100, 2),
        }
        for normalized, count in question_counts.most_common(8)
        if count > 1
    ]

    return {
        "assistant": {
            "slug": ASSISTANT_SLUG,
            "namespace": KNOWLEDGE_NAMESPACE,
        },
        "period": {
            "days": period_days,
            "timezone": timezone_name,
            "start_at": period_start.isoformat(),
            "end_at": current_time.isoformat(),
        },
        "updated_at": current_time.isoformat(),
        "totals": {
            "queries": len(user_messages),
            "users": len(active_user_ids),
            "conversations": len(active_conversation_ids),
            "messages": len(timestamped_messages),
            "assistant_responses": len(assistant_messages),
            "successful_responses": len(successful_responses),
            "failed_responses": len(failed_responses),
            "success_rate": round(success_rate, 2),
        },
        "response_times": {
            "total_avg": _round_or_none(_average(total_durations)),
            "total_p95": _round_or_none(_percentile(total_durations)),
            "pinecone_avg": _round_or_none(_average(pinecone_durations)),
            "pinecone_p95": _round_or_none(_percentile(pinecone_durations)),
            "llm_avg": _round_or_none(_average(llm_durations)),
            "llm_p95": _round_or_none(_percentile(llm_durations)),
            "peak_hour": f"{peak_hour:02d}:00",
            "peak_count": peak_count,
        },
        "daily_volume": daily_volume,
        "hourly_usage": hourly_usage,
        "recurring_questions": recurring_questions,
        "data_quality": {
            "users_loaded": len(users),
            "conversations_loaded": len(conversations),
            "cora_conversations": len(cora_conversations),
            "messages_loaded": len(messages),
            "messages_without_timestamp": messages_without_timestamp,
            "responses_with_total_timing": len(total_durations),
            "responses_with_pinecone_timing": len(pinecone_durations),
            "responses_with_llm_timing": len(llm_durations),
        },
    }
