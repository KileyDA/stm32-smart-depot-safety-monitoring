#Parse and validate incoming serial messages
# keeping communication logic separate from future website
import logging

logger = logging.getLogger(__name__)


def parse_status(message):
    if not isinstance(message, str):
        logger.warning("Rejected %r: message is not a string", message)
        return None

    parts = message.split(",")

    #Expected format:STATE,adc,motion,alert,acknowledged,pwm
    if parts[0] != "STATE":
        logger.warning("Rejected %r: does not start with STATE", message)
        return None

    if len(parts) != 6 :
        logger.warning("Rejected %r: expected 6 fields, got %d", message, len(parts))
        return None

    try:
        adc,motion,alert,acknowledged,pwm = map(int, parts[1:])
    except ValueError:
        logger.warning("Rejected %r: values must be whole numbers", message)
        return None

    #Reject malformed or out-of-range readings
    if not (0 <= adc <= 4095):
        logger.warning("Rejected %r: adc must be 0-4095", message)
        return None

    if not (0 <= pwm <= 100):
        logger.warning("Rejected %r: brightness must be 0-100", message)
        return None

    if any(value not in (0, 1) for value in (motion, alert, acknowledged)):
        logger.warning("Rejected %r: flags must be 0 or 1", message)
        return None
    
    return {
        "adc_value": adc,
        "motion_detected": bool(motion),
        "alert_active": bool(alert),
        "alert_acknowledged": bool(acknowledged),
        "brightness": pwm,
    }
    

