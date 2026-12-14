"""Unit tests for todo.errors and todo.models."""

import pytest

from todo.errors import (
    DataFileError,
    ExportError,
    ImportError_,
    TaskNotFoundError,
    TodoError,
    ValidationError,
)
from todo.models import (
    Task,
    validate_description,
    validate_due_date,
    validate_id,
    validate_priority,
    validate_status,
    validate_title,
)


class TestErrorHierarchy:
    @pytest.mark.parametrize(
        "exc_cls",
        [ValidationError, TaskNotFoundError, ImportError_, ExportError, DataFileError],
    )
    def test_exceptions_inherit_from_todo_error(self, exc_cls: type[TodoError]) -> None:
        err = exc_cls("boom")
        assert isinstance(err, TodoError)
        assert isinstance(err, Exception)
        assert str(err) == "boom"

    def test_exception_types_are_distinct(self) -> None:
        classes = {ValidationError, TaskNotFoundError, ImportError_, ExportError, DataFileError}
        assert len(classes) == 5


class TestValidateId:
    @pytest.mark.parametrize("value", [1, 2, 99, 1000])
    def test_valid_ids(self, value: int) -> None:
        assert validate_id(value) == value

    @pytest.mark.parametrize("value", [0, -1, -99, True, False, "1", 1.5, None])
    def test_invalid_ids(self, value: object) -> None:
        with pytest.raises(ValidationError, match="^invalid id$"):
            validate_id(value)


class TestValidateTitle:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("Buy bread", "Buy bread"),
            ("  Buy bread  ", "Buy bread"),
            ("a" * 100, "a" * 100),
            ("  " + "a" * 100 + "  ", "a" * 100),
        ],
    )
    def test_valid_titles(self, raw: str, expected: str) -> None:
        assert validate_title(raw) == expected

    @pytest.mark.parametrize("raw", ["", "   ", "\t\n", None])
    def test_empty_or_missing_title(self, raw: object) -> None:
        with pytest.raises(ValidationError, match="^title is required$"):
            validate_title(raw)

    @pytest.mark.parametrize("raw", ["a" * 101, " " + "a" * 101 + " "])
    def test_title_too_long(self, raw: str) -> None:
        with pytest.raises(ValidationError, match="^title too long$"):
            validate_title(raw)

    @pytest.mark.parametrize("raw", [123, True, ["Buy bread"]])
    def test_non_string_title(self, raw: object) -> None:
        with pytest.raises(ValidationError, match="^invalid title$"):
            validate_title(raw)


class TestValidateDescription:
    @pytest.mark.parametrize("raw", ["", "Call Mom", "  keeps whitespace  ", "x" * 500])
    def test_valid_descriptions(self, raw: str) -> None:
        assert validate_description(raw) == raw

    def test_description_too_long(self) -> None:
        with pytest.raises(ValidationError, match="^description too long$"):
            validate_description("x" * 501)

    @pytest.mark.parametrize("raw", [None, 123, True, {}])
    def test_non_string_description(self, raw: object) -> None:
        with pytest.raises(ValidationError, match="^invalid description$"):
            validate_description(raw)


class TestValidatePriority:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("low", "low"),
            ("medium", "medium"),
            ("high", "high"),
            ("HIGH", "high"),
            ("Low", "low"),
            ("MeDiUm", "medium"),
        ],
    )
    def test_valid_priorities(self, raw: str, expected: str) -> None:
        assert validate_priority(raw) == expected

    @pytest.mark.parametrize("raw", ["urgent", "", " high", None, 1, True])
    def test_invalid_priorities(self, raw: object) -> None:
        with pytest.raises(ValidationError, match="^invalid priority$"):
            validate_priority(raw)


class TestValidateDueDate:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (None, None),
            ("2026-12-20", "2026-12-20"),
            ("2024-02-29", "2024-02-29"),
            ("2020-01-01", "2020-01-01"),
        ],
    )
    def test_valid_due_dates(self, raw: str | None, expected: str | None) -> None:
        assert validate_due_date(raw) == expected

    @pytest.mark.parametrize(
        "raw",
        [
            "20/12/2026",
            "2026-1-5",
            "20261220",
            "2026-02-30",
            "2025-02-29",
            "2026-13-01",
            "2026-00-10",
            "2026-01-00",
            "0000-01-01",
            " 2026-12-20",
            "2026-12-20 ",
            "",
            "none",
            "NONE",
            123,
            True,
            "\u0662\u0660\u0662\u0666-\u0661\u0662-\u0662\u0660",
        ],
    )
    def test_invalid_due_dates(self, raw: object) -> None:
        with pytest.raises(ValidationError, match="^invalid due date$"):
            validate_due_date(raw)

    @pytest.mark.parametrize("raw", ["", "none", "NONE", "None"])
    def test_clear_due_date_when_allowed(self, raw: str) -> None:
        assert validate_due_date(raw, allow_clear=True) is None

    @pytest.mark.parametrize("raw", [" none", "invalid", "2026-02-30"])
    def test_invalid_due_date_even_when_allow_clear(self, raw: str) -> None:
        with pytest.raises(ValidationError, match="^invalid due date$"):
            validate_due_date(raw, allow_clear=True)


class TestValidateStatus:
    @pytest.mark.parametrize("raw", ["pending", "done"])
    def test_valid_statuses(self, raw: str) -> None:
        assert validate_status(raw) == raw

    @pytest.mark.parametrize("raw", ["blocked", "", "PENDING", "Done", None, 1])
    def test_invalid_statuses(self, raw: object) -> None:
        with pytest.raises(ValidationError, match="^invalid status$"):
            validate_status(raw)


class TestTaskModel:
    def test_defaults_and_normalization(self) -> None:
        task = Task(id=1, title="  Study  ", priority="HIGH")
        assert task.id == 1
        assert task.title == "Study"
        assert task.description == ""
        assert task.priority == "high"
        assert task.due_date is None
        assert task.status == "pending"

    def test_to_dict(self) -> None:
        task = Task(
            id=2,
            title="Read",
            description="Chapter 3",
            priority="low",
            due_date="2026-12-20",
            status="done",
        )
        assert task.to_dict() == {
            "id": 2,
            "title": "Read",
            "description": "Chapter 3",
            "priority": "low",
            "due_date": "2026-12-20",
            "status": "done",
        }

    def test_from_dict_minimal_and_ignores_extra_fields(self) -> None:
        task = Task.from_dict({"id": 1, "title": "  Study  ", "extra": "ignored"})
        assert task == Task(
            id=1,
            title="Study",
            description="",
            priority="medium",
            due_date=None,
            status="pending",
        )

    def test_from_dict_assign_id_ignores_source_id(self) -> None:
        task = Task.from_dict({"id": "bad", "title": "Imported"}, assign_id=3)
        assert task.id == 3
        assert task.title == "Imported"

    def test_from_dict_rejects_non_object(self) -> None:
        with pytest.raises(ValidationError, match="^expected object$"):
            Task.from_dict([123])

    @pytest.mark.parametrize(
        ("payload", "expected_error"),
        [
            ({"id": 1}, "title is required"),
            ({"id": 1, "title": "Ok", "description": None}, "invalid description"),
            ({"id": 1, "title": "Ok", "priority": None}, "invalid priority"),
            ({"id": 1, "title": "Ok", "status": None}, "invalid status"),
            (
                {"id": 1, "title": "", "description": 123, "priority": "bad"},
                "title is required",
            ),
            (
                {"id": 1, "title": "Ok", "description": 123, "priority": "bad"},
                "invalid description",
            ),
            (
                {"id": 1, "title": "Ok", "description": "d", "priority": "bad", "due_date": "bad"},
                "invalid priority",
            ),
            (
                {"id": 1, "title": "Ok", "due_date": "bad", "status": "bad"},
                "invalid due date",
            ),
            (
                {"id": 1, "title": "Ok", "status": "bad"},
                "invalid status",
            ),
        ],
    )
    def test_from_dict_field_validation_and_order(
        self, payload: dict[str, object], expected_error: str
    ) -> None:
        with pytest.raises(ValidationError, match=f"^{expected_error}$"):
            Task.from_dict(payload)
