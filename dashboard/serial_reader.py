import logging

import serial
from protocol import parse_status

PORT = "COM9"
BAUD_RATE = 115200

logger = logging.getLogger(__name__)


def process_data(data):
    if not data:
        return

    message = data.decode("utf-8", errors="replace").strip()

    if message == "STM32 READY":
        logger.info("STM32 initialized successfully!")
        return

    status = parse_status(message)

    if status is not None:
        logger.info("%s", status)
    else:
        logger.warning("Unkown message:%s", message)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    with serial.Serial(PORT, BAUD_RATE, timeout=1) as stm32:
        logger.info("Connected to STM32 on %s", PORT)
        try:
            while True:
                data = stm32.readline()
                process_data(data)
        except KeyboardInterrupt:
            logger.info("Disconnecting from STM32...")

