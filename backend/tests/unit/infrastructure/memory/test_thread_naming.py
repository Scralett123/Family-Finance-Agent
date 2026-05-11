# tests/unit/infrastructure/memory/test_thread_naming.py
"""Unit tests for LangGraph thread ID naming convention."""

from uuid import UUID, uuid4

import pytest

from src.infrastructure.memory.thread_naming import (
    analyst_thread_id,
    bookkeeper_thread_id,
    parse_thread_id,
    planner_thread_id,
)


def _make_ids() -> tuple[UUID, UUID]:
    return uuid4(), uuid4()


class TestThreadIdGeneration:
    def test_analyst_thread_id_format(self) -> None:
        fid, uid = _make_ids()
        tid = analyst_thread_id(fid, uid)
        assert tid == f"{fid}:{uid}:analyst"

    def test_planner_thread_id_format(self) -> None:
        fid, uid = _make_ids()
        tid = planner_thread_id(fid, uid)
        assert tid == f"{fid}:{uid}:planner"

    def test_bookkeeper_thread_id_format(self) -> None:
        fid, uid = _make_ids()
        tid = bookkeeper_thread_id(fid, uid)
        assert tid == f"{fid}:{uid}:bookkeeper"

    def test_different_users_produce_different_ids(self) -> None:
        fid = uuid4()
        uid1, uid2 = uuid4(), uuid4()
        assert analyst_thread_id(fid, uid1) != analyst_thread_id(fid, uid2)

    def test_different_families_produce_different_ids(self) -> None:
        fid1, fid2 = uuid4(), uuid4()
        uid = uuid4()
        assert analyst_thread_id(fid1, uid) != analyst_thread_id(fid2, uid)

    def test_different_agent_types_produce_different_ids(self) -> None:
        fid, uid = _make_ids()
        assert analyst_thread_id(fid, uid) != planner_thread_id(fid, uid)
        assert analyst_thread_id(fid, uid) != bookkeeper_thread_id(fid, uid)
        assert planner_thread_id(fid, uid) != bookkeeper_thread_id(fid, uid)


class TestParseThreadId:
    def test_roundtrip_analyst(self) -> None:
        fid, uid = _make_ids()
        tid = analyst_thread_id(fid, uid)
        parsed_fid, parsed_uid, agent_type = parse_thread_id(tid)
        assert parsed_fid == fid
        assert parsed_uid == uid
        assert agent_type == "analyst"

    def test_roundtrip_planner(self) -> None:
        fid, uid = _make_ids()
        tid = planner_thread_id(fid, uid)
        parsed_fid, parsed_uid, agent_type = parse_thread_id(tid)
        assert parsed_fid == fid
        assert parsed_uid == uid
        assert agent_type == "planner"

    def test_roundtrip_bookkeeper(self) -> None:
        fid, uid = _make_ids()
        tid = bookkeeper_thread_id(fid, uid)
        _, _, agent_type = parse_thread_id(tid)
        assert agent_type == "bookkeeper"

    def test_invalid_format_raises(self) -> None:
        with pytest.raises(ValueError):
            parse_thread_id("not-a-valid-thread-id")
