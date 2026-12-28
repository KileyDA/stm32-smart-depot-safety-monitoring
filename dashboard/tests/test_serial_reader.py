import logging

import pytest

from serial_reader import process_data

STATUS_LOG = str(
    {
        "adc_value": 2345,
        "motion_detected": False,
        "alert_active": True,
        "alert_acknowledged": True,
        "brightness": 35,
    }
)


@pytest.mark.parametrize(
    "data, level, expected_log",
    [
        (b"STM32 READY\r\n", logging.INFO, "STM32 initialized successfully!"),
        (b"STATE,2345,0,1,1,35\n", logging.INFO, STATUS_LOG),
        (b"STATE,2345,0,1,1,35\r\n", logging.INFO, STATUS_LOG),
        (b"STATE,2345,0,1,1,35   \r\n", logging.INFO, STATUS_LOG),
        (b"\r\n", logging.WARNING, "Unkown message:"),
        (b"\xff\xfeSTATUS\n", logging.WARNING, "Unkown message:\ufffd\ufffdSTATUS"),
        (b"DEBUG: sensor calibrating\n", logging.WARNING, "Unkown message:DEBUG: sensor calibrating"),
        (b"24.5,OK\n", logging.WARNING, "Unkown message:24.5,OK"),
    ],
)
def test_process_data_logs_message(data, level, expected_log, caplog):
    caplog.set_level(logging.INFO)

    process_data(data)

    # parse_status logs its own warnings, which test_protocol.py covers
    logs = [record for record in caplog.record_tuples if record[0] == "serial_reader"]
    assert logs == [("serial_reader", level, expected_log)]


def test_read_timeout_logs_nothing(caplog):
    caplog.set_level(logging.INFO)

    process_data(b"")

    assert caplog.record_tuples == []
