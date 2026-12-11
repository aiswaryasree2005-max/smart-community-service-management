import os
import re
import logging
import requests
from django.utils import timezone
from django.conf import settings
from requests.models import SMSNotification

logger = logging.getLogger(__name__)

def clean_indian_phone_number(phone):
    """
    Normalizes any Indian phone number format (+91 9876543210, 09876543210, 98765-43210)
    into a clean 10-digit mobile number for Indian SMS gateways.
    """
    if not phone:
        return ""
    digits = re.sub(r'\D', '', str(phone))
    # Strip country code 91 if 12 digits
    if len(digits) == 12 and digits.startswith('91'):
        digits = digits[2:]
    # Strip leading zero if 11 digits
    elif len(digits) == 11 and digits.startswith('0'):
        digits = digits[1:]
    return digits if len(digits) == 10 else ""

def validate_phone_number(phone):
    """Validates that the phone number is a valid 10-digit Indian mobile number."""
    return bool(clean_indian_phone_number(phone))

def mask_phone_number(phone):
    """Masks phone number showing only the last 4 digits (e.g. ******1234)."""
    if not phone:
        return "******"
    digits = re.sub(r'\D', '', str(phone))
    if len(digits) >= 4:
        return f"******{digits[-4:]}"
    return "******"

def send_sms(phone_number, message):
    """
    Sends an SMS message to an Indian phone number.
    Supports Fast2SMS (India's leading developer-friendly legal SMS gateway).
    Configurable via environment variables:
      - FAST2SMS_API_KEY or SMS_API_KEY
    If no API key is provided, safely runs in Simulation Mode for testing/evaluations.
    """
    clean_phone = clean_indian_phone_number(phone_number)
    if not clean_phone:
        logger.warning(f"SMS dispatch aborted: '{phone_number}' is not a valid 10-digit Indian phone number.")
        return False, "Invalid phone number (must be a valid 10-digit Indian mobile number)"

    api_key = getattr(settings, 'FAST2SMS_API_KEY', '').strip() or os.environ.get('FAST2SMS_API_KEY', '').strip() or os.environ.get('SMS_API_KEY', '').strip()

    # If Fast2SMS API Key is present, dispatch REAL cellular SMS!
    if api_key:
        try:
            logger.info(f"Dispatching REAL SMS via Fast2SMS to {mask_phone_number(clean_phone)}...")
            url = "https://www.fast2sms.com/dev/bulkV2"
            headers = {
                "authorization": api_key,
                "Content-Type": "application/x-www-form-urlencoded"
            }
            data = {
                "route": "q",
                "message": message,
                "language": "english",
                "flash": 0,
                "numbers": clean_phone,
            }
            resp = requests.post(url, data=data, headers=headers, timeout=10)
            res_json = resp.json() if resp.headers.get('content-type', '').startswith('application/json') else {}
            
            if resp.status_code == 200 and res_json.get('return') is True:
                logger.info(f"REAL SMS successfully delivered to {mask_phone_number(clean_phone)}! ReqId: {res_json.get('request_id')}")
                return True, "SMS delivered to mobile phone successfully via Fast2SMS"
            else:
                err_msg = res_json.get('message', [resp.text])[0] if isinstance(res_json.get('message'), list) else str(res_json.get('message', resp.text))
                logger.warning(f"Fast2SMS rejected dispatch: {err_msg}")
                return False, f"Fast2SMS error: {err_msg}"
        except Exception as exc:
            logger.error(f"HTTP error connecting to Fast2SMS: {exc}")
            return False, f"SMS Gateway connection error: {str(exc)}"

    # Default: Safe Simulation Mode (records in DB and logs to console without error)
    logger.info(f"[SIMULATED SMS TO RESIDENT] Phone: {mask_phone_number(clean_phone)} | Msg: {message}")
    return True, "Simulated SMS dispatched (To enable real SMS delivery, configure FAST2SMS_API_KEY)"

def send_completion_sms(service_request, staff_user=None):
    """
    Dispatches a completion SMS notification directly to the RESIDENT who submitted the complaint.
    Ensures:
      - SMS is sent to the Resident's mobile number.
      - Sent only ONCE per request completion (deduplication rule).
      - Records SMSNotification record in database with SENT or FAILED status.
      - Never throws uncaught errors so the request status remains COMPLETED.
    """
    if not service_request or not service_request.resident:
        return None

    resident = service_request.resident
    staff = staff_user or service_request.assigned_staff

    # Deduplication check
    existing = SMSNotification.objects.filter(
        request=service_request,
        notification_type=SMSNotification.TYPE_COMPLETED,
        status=SMSNotification.STATUS_SENT
    ).first()
    if existing:
        logger.info(f"Completion SMS already sent for {service_request.request_id}. Skipping duplicate.")
        return existing

    phone = resident.phone or ''
    resident_name = resident.get_full_name() or resident.username
    staff_name = (staff.get_full_name() or staff.username) if staff else 'Community Maintenance Team'

    message_body = (
        f"Smart Community Alert\n\n"
        f"Dear {resident_name}, your request {service_request.request_id} has been marked as COMPLETED.\n\n"
        f"Category: {service_request.category.category_name}\n"
        f"Priority: {service_request.get_admin_priority_display()}\n"
        f"Attended by: {staff_name}\n\n"
        f"Please rate the service on your dashboard.\n"
        f"Thank you!"
    )

    success, note = send_sms(phone, message_body)
    status = SMSNotification.STATUS_SENT if success else SMSNotification.STATUS_FAILED
    sent_time = timezone.now() if success else None

    notification = SMSNotification.objects.create(
        recipient=resident,
        staff=staff,
        request=service_request,
        phone_number=phone if phone else 'N/A',
        message=message_body,
        notification_type=SMSNotification.TYPE_COMPLETED,
        status=status,
        sent_at=sent_time
    )
    return notification
