import logging

import pytest

from protocol import parse_status

logger = logging.getLogger(__name__)


def test_valid_message():
    message = "STATE,2345,0,1,1,35"
    result = parse_status(message)
    logger.info("%r -> %s", message, result)

    assert result == {
        "adc_value": 2345,
        "motion_detected": False,
        "alert_active": True,
        "alert_acknowledged": True,
        "brightness": 35,
    }


@pytest.mark.parametrize(
    "message",
    [
        "2345,0,1,1,35",
        "S,2345,0,1,1,35",
        "STATE,2345,0,1,1,35,245",
        "STATE,Dog,0,1,1,35",
        "STATE,-2345,0,1,1,35",
        "STATE,4096,0,1,1,35",
        "STATE,2345,0,1,1,-35",
        "STATE,2345,0,1,1,101",
        "STATE,2345,2,1,1,35",
        "STATE,2345,0,2,1,35",
        "STATE,2345,0,1,3,35",
        None,
        "",
        "STATE",
        2345,
        "STATE,23STATE,2345,0,1,1,35",
    ],
)
def test_invalid_message_returns_none(message):
    result = parse_status(message)
    logger.info("%r -> %s", message, result)

    assert result is None


@pytest.mark.parametrize(
    "message, expected_log",
    [
        (2345, "Rejected 2345: message is not a string"),
        ("S,2345,0,1,1,35", "Rejected 'S,2345,0,1,1,35': does not start with STATE"),
        ("STATE,2345,0,1,1", "Rejected 'STATE,2345,0,1,1': expected 6 fields, got 5"),
        ("STATE,Dog,0,1,1,35", "Rejected 'STATE,Dog,0,1,1,35': values must be whole numbers"),
        ("STATE,4096,0,1,1,35", "Rejected 'STATE,4096,0,1,1,35': adc must be 0-4095"),
        ("STATE,2345,0,1,1,101", "Rejected 'STATE,2345,0,1,1,101': brightness must be 0-100"),
        ("STATE,2345,2,1,1,35", "Rejected 'STATE,2345,2,1,1,35': flags must be 0 or 1"),
    ],
)
def test_invalid_message_logs_reason(message, expected_log, caplog):
    parse_status(message)

    assert caplog.record_tuples == [("protocol", logging.WARNING, expected_log)]


def test_valid_message_logs_nothing(caplog):
    parse_status("STATE,2345,0,1,1,35")

    assert caplog.record_tuples == []
