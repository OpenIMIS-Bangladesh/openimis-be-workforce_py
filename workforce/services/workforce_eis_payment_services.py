import logging

from OpenSSL.rand import status
from core.models import user
from core.services import BaseService
from pamqp.decode import double
from workforce.models import WorkforceEmployeeDependent, WorkforceApplication, WorkforceEmployee, WorkforceFactory, \
    WorkforceEisPaymentProcess, Bank, WorkforceEisPaymentDisbursement, WorkforceEisPaymentDisbursementStage
from datetime import datetime, timezone, date
import requests
import json
from django.db.models import Sum, Q
import os
import base64
from datetime import date, datetime
from dateutil.relativedelta import relativedelta
from math import floor
from workforce.services.helper_service import generate_beneficiary_id
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, ROUND_CEILING
from dateutil.relativedelta import relativedelta
from django.db import transaction
from datetime import date, datetime
from dateutil.relativedelta import relativedelta
from dateutil import parser
from calendar import monthrange
import copy

logger = logging.getLogger(__name__)


def extract_uuid(encoded_str):
    decoded = base64.b64decode(encoded_str).decode()
    return decoded.split(":")[1]


def safe_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_decimal(value, default=Decimal("0.0")):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return default


def calculate_age_in_months(effective_date):
    if not effective_date:
        return None

    if isinstance(effective_date, str):
        try:
            eff_date = datetime.strptime(effective_date, "%Y-%m-%d %H:%M:%S.%f %z")
        except ValueError:
            try:
                eff_date = datetime.strptime(effective_date, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                eff_date = datetime.strptime(effective_date, "%Y-%m-%d")
    elif isinstance(effective_date, date):
        eff_date = datetime.combine(effective_date, datetime.min.time())
    else:
        eff_date = effective_date

    now = datetime.now(timezone.utc)

    months = (now.year - eff_date.year) * 12 + (now.month - eff_date.month)

    if now.day < eff_date.day:
        months -= 1

    return months


# def parse_frontend_date(date_str):
#     """Parses Y-m-d string to date object. Returns None if empty/invalid."""
#     if not date_str or date_str == "":
#         return None
#     try:
#         return datetime.strptime(date_str, "%Y-%m-%d").date()
#     except ValueError:
#         return None
def parse_frontend_date(date_val):
    """Safely converts any string, date, or datetime into a date object. Returns None if invalid or empty."""
    if not date_val or date_val in ("null", "undefined", ""):
        return None
    if isinstance(date_val, datetime):
        return date_val.date()
    if isinstance(date_val, date):
        return date_val
    try:
        return parser.parse(str(date_val)).date()
    except Exception:
        return None

#
# def calculate_months_difference(start_date, end_date):
#     """Calculates the number of months between two dates."""
#     if not start_date or not end_date:
#         return 0
#     diff = relativedelta(end_date, start_date)
#     return diff.years * 12 + diff.months
def calculate_months_difference(start_date, end_date):
    """Calculates the number of months between two dates safely."""
    s = parse_frontend_date(start_date)
    e = parse_frontend_date(end_date)
    if not s or not e:
        return 0
    diff = relativedelta(e, s)
    return diff.years * 12 + diff.months

THREE_DECIMAL = Decimal("0.001")


def round_three(value):
    return value.quantize(THREE_DECIMAL, rounding=ROUND_HALF_UP)


class WorkforceEisPaymentServices(BaseService):
    OBJECT_TYPE = WorkforceEisPaymentProcess

    def create(self, obj_data):
        return super().create(obj_data)

    def update(self, obj_data):
        return super().update(obj_data)

    def create_payment_schedule(user, workforce_application_id, count_of_distinct_application=0,
                                old_beneficiary_id=None):
        workforce_application = WorkforceApplication.objects.get(id=workforce_application_id)
        association = workforce_application.association_type
        accident_type = workforce_application.application_type
        # interactive_user = InteractiveUser.objects.get(id=user.id) if user else None

        # count_of_distinct_application = count_of_distinct_application+1
        if count_of_distinct_application == 0:
            count_of_distinct_application = (
                WorkforceEisPaymentProcess.objects
                .values("workforce_application_id")
                .distinct()
                .count()
            )
            count_of_distinct_application += 1
        if old_beneficiary_id is not None:
            splitted_old_bid = old_beneficiary_id.split(".")
            serial_number = int(splitted_old_bid[3])
        else:
            serial_number = count_of_distinct_application
        if workforce_application.application_type == "disabilityAssistance":
            bank_info = json.loads(workforce_application.employee_bank_info)
            bank_id = (
                base64.b64decode(bank_info[0]["branch"]["id"])
                .decode("utf-8")
                .split(":")[1]
            )
            bank_instance = Bank.objects.get(id=bank_id)

            approved_amount = safe_decimal(
                workforce_application.eis_approved_amount) if workforce_application.eis_approved_amount is not None else 0
            now = datetime.now()

            beneficiary_id = old_beneficiary_id if old_beneficiary_id is not None else generate_beneficiary_id(
                association, workforce_application.id, count_of_distinct_application
            )

            # ---------- SAVE FULL MONTH PAYMENTS ----------
            if WorkforceEisPaymentProcess.objects.filter(workforce_application=workforce_application).exists():
                return False
            if approved_amount != 0:
                payment_obj = WorkforceEisPaymentProcess(
                    workforce_application=workforce_application,
                    bank=bank_instance,
                    bank_account_no=bank_info[0]["accountNumber"],
                    routing_number=bank_info[0]["routingNumber"] if "routingNumber" in bank_info[
                        0] else bank_instance.routing_number,
                    bank_account_holder_name=bank_info[0]["accountHolderName"],
                    eis_payment_type="monthly",
                    eis_calculated_amount=abs(workforce_application.eis_calculated_amount),
                    eis_approved_amount=abs(workforce_application.eis_approved_amount),
                    eis_initial_replacement_rate=abs(workforce_application.initial_replacement_rate),
                    eis_initial_monthly_amount=abs(workforce_application.eis_initial_monthly_amount),
                    eis_monthly_amount=abs(workforce_application.eis_monthly_amount),
                    month_index=now.month,
                    year=now.year,
                    processing_date=date.today(),
                    beneficiary_id=beneficiary_id,
                    is_disbursed=False,
                    approved="yes",
                    payable_amount=abs(workforce_application.eis_monthly_amount),
                    phone_number=workforce_application.workforce_employee.phone_number or None,
                    serial_number=serial_number
                )
                payment_obj.save(username=user.username)
            return None
        else:
            accident_info_json = json.loads(
                workforce_application.employee_accident_info) if workforce_application.employee_accident_info else None
            if accident_info_json is None:
                return False
            dependents = WorkforceEmployeeDependent.objects.filter(workforce_application=workforce_application)
            dependent_count = 0
            beneficiary_id_of_employee = ""
            for dep in dependents:
                if dep.bank_id is None:
                    continue
                if WorkforceEisPaymentProcess.objects.filter(workforce_employee_dependent=dep).exists():
                    continue
                if dep.is_eligible and dep.eis_approved_amount is not None and dep.eis_approved_amount != 0:
                    bank_instance = Bank.objects.get(id=dep.bank_id)
                    now = datetime.now()
                    dependent_count = dependent_count + 1
                    beneficiary_id = old_beneficiary_id if old_beneficiary_id is not None else generate_beneficiary_id(
                        association, workforce_application.id, count_of_distinct_application, str(dependent_count))

                    payment_obj = WorkforceEisPaymentProcess(
                        workforce_application=workforce_application,
                        bank=bank_instance,
                        bank_account_no=dep.bank_account_no,
                        routing_number=dep.routing_number,
                        bank_account_holder_name=dep.bank_account_holder_name,
                        eis_payment_type="monthly",
                        eis_calculated_amount=abs(dep.eis_calculated_amount),
                        eis_approved_amount=abs(dep.eis_approved_amount),
                        eis_initial_replacement_rate=abs(dep.initial_replacement_rate),
                        eis_initial_monthly_amount=abs(dep.eis_initial_monthly_amount),
                        eis_monthly_amount=abs(dep.eis_monthly_amount),
                        month_index=now.month,
                        workforce_employee_dependent=dep,
                        year=now.year,
                        processing_date=date.today(),
                        beneficiary_id=beneficiary_id,
                        is_disbursed=False,
                        approved="yes",
                        payable_amount=abs(dep.eis_monthly_amount),
                        phone_number=dep.phone_number or None,
                        serial_number=serial_number
                    )
                    payment_obj.save(username=user.username)
                else:
                    continue

    @transaction.atomic
    def update_beneficiary(self, user, data):

        MIN_ALLOWED_AMOUNT = Decimal("0.00")
        ZERO = Decimal("0.00")
        RECOVERY_PRECISION = Decimal("0.001")

        today = date.today()

        try:
            with transaction.atomic():

                # --------------------------------------------------
                # 1. Fetch and lock main beneficiary
                # --------------------------------------------------

                main_beneficiary = (
                    WorkforceEisPaymentProcess.objects
                    .select_for_update()
                    .filter(
                        beneficiary_id=data.get("beneficiary_id"),
                        status="active",
                        is_deleted=False
                    )
                    .first()
                )

                if not main_beneficiary:
                    return "Active beneficiary not found"

                # --------------------------------------------------
                # 2. Parse dates and amounts
                # --------------------------------------------------

                beneficiary_next_status = data.get("beneficiary_status")

                event_date = parse_frontend_date(
                    data.get("remarriage_or_death_date")
                )

                increment_date = parse_frontend_date(
                    data.get("increment_date")
                )

                decrement_date = parse_frontend_date(
                    data.get("decrement_date")
                )

                main_increment_amount = (
                    safe_decimal(data.get("increment_amount", 0))
                    if increment_date else ZERO
                )

                main_decrement_amount = (
                    safe_decimal(data.get("decrement_amount", 0))
                    if decrement_date else ZERO
                )

                # --------------------------------------------------
                # 3. Helper to create a new beneficiary version
                # --------------------------------------------------

                def create_new_version(old_row, **updates):

                    old_row.status = "inactive"
                    old_row.save(username=user.username)

                    new_row = copy.copy(old_row)
                    new_row.pk = None
                    new_row._state.adding = True

                    new_row.processing_date = today
                    new_row.status = "active"

                    for field, value in updates.items():
                        setattr(new_row, field, value)

                    new_row.save(username=user.username)

                    return new_row

                # --------------------------------------------------
                # 4. Handle CLOSED beneficiary
                # --------------------------------------------------

                if beneficiary_next_status == "closed":

                    if not event_date:
                        return "Remarriage or death date is required"

                    # Fetch the last payment date
                    main_beneficiary_last_payment = (
                        WorkforceEisPaymentDisbursementStage.objects
                        .filter(
                            beneficiary_id=main_beneficiary.beneficiary_id,
                            is_deleted=False
                        )
                        .order_by("-year", "-month_index")
                        .first()
                    )

                    # Payments after the event month
                    payments_after_event = (
                        WorkforceEisPaymentDisbursementStage.objects
                        .filter(
                            (
                                    Q(year__gt=event_date.year) |
                                    Q(
                                        year=event_date.year,
                                        month_index__gt=event_date.month
                                    )
                            ),
                            workforce_application_id=(
                                main_beneficiary.workforce_application_id
                            ),
                            is_deleted=False
                        )
                    )

                    total_paid_amount = sum(
                        (
                            safe_decimal(payment.paid_amount)
                            for payment in payments_after_event
                        ),
                        ZERO
                    )

                    # --------------------------------------------------
                    # 5. Parse other beneficiary information
                    # --------------------------------------------------

                    try:
                        other_beneficiaries = json.loads(
                            data.get("other_beneficiary_data") or "{}"
                        )

                        if not isinstance(other_beneficiaries, dict):
                            return "Invalid other_beneficiary_data format"

                    except (json.JSONDecodeError, TypeError):
                        return "Invalid other_beneficiary_data JSON"

                    total_should_have_been_paid_amount = ZERO
                    other_beneficiary_rows = {}

                    for bid, details in other_beneficiaries.items():

                        if not isinstance(details, dict):
                            raise ValueError(
                                f"Invalid details for beneficiary {bid}"
                            )

                        increment = safe_decimal(
                            details.get("incrementAmount", 0)
                        )

                        # Fetch and lock the active beneficiary
                        old_other = (
                            WorkforceEisPaymentProcess.objects
                            .select_for_update()
                            .filter(
                                beneficiary_id=bid,
                                status="active",
                                is_deleted=False
                            )
                            .first()
                        )

                        if not old_other:
                            raise ValueError(
                                f"Active beneficiary not found: {bid}"
                            )

                        other_beneficiary_rows[bid] = {
                            "row": old_other,
                            "increment": increment
                        }

                        # Calculate what this beneficiary should have received
                        beneficiary_payments_after_event = (
                            WorkforceEisPaymentDisbursementStage.objects
                            .filter(
                                (
                                        Q(year__gt=event_date.year) |
                                        Q(
                                            year=event_date.year,
                                            month_index__gt=event_date.month
                                        )
                                ),
                                beneficiary_id=bid,
                                is_deleted=False
                            )
                        )

                        for payment in beneficiary_payments_after_event:
                            total_should_have_been_paid_amount += (
                                    increment +
                                    safe_decimal(payment.paid_amount)
                            )

                    # --------------------------------------------------
                    # 6. Calculate total overpayment
                    # --------------------------------------------------

                    total_overpayment = (
                            total_paid_amount -
                            total_should_have_been_paid_amount
                    )

                    # --------------------------------------------------
                    # 7. Calculate monthly recovery capacity
                    # --------------------------------------------------

                    decrement_end_date = None
                    months_needed = 0

                    if total_overpayment > ZERO:

                        monthly_capacity = ZERO

                        for item in other_beneficiary_rows.values():
                            old_other = item["row"]
                            increment = item["increment"]

                            max_monthly = (
                                    safe_decimal(old_other.payable_amount)
                                    + increment
                            )

                            capacity = max(
                                max_monthly - MIN_ALLOWED_AMOUNT,
                                ZERO
                            )

                            monthly_capacity += capacity

                        # If there is no positive monthly capacity,
                        # extending the recovery period cannot help.
                        if monthly_capacity <= ZERO:
                            raise ValueError(
                                "No monthly recovery capacity available "
                                "for the other beneficiaries."
                            )

                        # Calculate how many months are required.
                        # This automatically extends the recovery period
                        # when the overpayment cannot be recovered in
                        # the initially available month.
                        months_needed = int(
                            (
                                    total_overpayment / monthly_capacity
                            ).to_integral_value(rounding=ROUND_CEILING)
                        )

                        # Determine the last payment date
                        if main_beneficiary_last_payment:

                            last_year = int(
                                main_beneficiary_last_payment.year
                            )

                            last_month = int(
                                main_beneficiary_last_payment.month_index
                            )

                            last_day = monthrange(
                                last_year,
                                last_month
                            )[1]

                            last_payment_date = date(
                                last_year,
                                last_month,
                                last_day
                            )

                        else:
                            last_payment_date = today

                        # Extend the recovery end date according to
                        # the number of months required.
                        decrement_end_date = (
                                last_payment_date +
                                relativedelta(months=months_needed)
                        )

                        # --------------------------------------------------
                        # 8. Calculate monthly recovery amount
                        # --------------------------------------------------

                        # Distribute the total overpayment across the
                        # required recovery months.
                        monthly_recovery_target = (
                                total_overpayment / Decimal(months_needed)
                        ).quantize(
                            RECOVERY_PRECISION,
                            rounding=ROUND_CEILING
                        )

                        remaining_monthly_recovery = monthly_recovery_target

                        # --------------------------------------------------
                        # 9. Apply monthly recovery to other beneficiaries
                        # --------------------------------------------------

                        for bid, item in other_beneficiary_rows.items():
                            old_other = item["row"]
                            increment = item["increment"]

                            old_monthly = safe_decimal(
                                old_other.payable_amount
                            )

                            max_monthly = old_monthly + increment

                            # Maximum amount that can be deducted
                            # from this beneficiary every month.
                            max_recoverable = max(
                                max_monthly - MIN_ALLOWED_AMOUNT,
                                ZERO
                            )

                            # Allocate part of the monthly recovery
                            # target to this beneficiary.
                            monthly_deduction = min(
                                max_recoverable,
                                remaining_monthly_recovery
                            )

                            remaining_monthly_recovery -= monthly_deduction

                            # Create a new version with the monthly
                            # increment and recovery deduction.
                            create_new_version(
                                old_other,

                                increment_amount=increment,
                                increment_date=event_date,

                                temp_decrement_amount=(
                                    monthly_deduction
                                    if monthly_deduction > ZERO
                                    else None
                                ),
                                decrement_date=None,
                                temp_decrement_date=event_date,
                                decrement_end_date=decrement_end_date,
                                temp_decrement_month_needed=Decimal(str(months_needed)).quantize(
                                    Decimal("0.001"),
                                    rounding=ROUND_HALF_UP
                                ),
                                temp_decrement_month_handled = Decimal("0.000"),
                                payable_amount=(
                                        max_monthly
                                )
                            )

                        # This is a consistency check for the monthly
                        # allocation, not a check against the total debt.
                        if remaining_monthly_recovery > ZERO:
                            raise ValueError(
                                "Unable to allocate the monthly recovery "
                                "amount among the other beneficiaries."
                            )

                    # --------------------------------------------------
                    # 10. Close main beneficiary
                    # --------------------------------------------------

                    create_new_version(
                        main_beneficiary,

                        beneficiary_status="closed",
                        reason=data.get("reason"),
                        remarks=data.get("remarks"),

                        remarriage_or_death_date=event_date,

                        last_live_check_date=None,
                        live_check_remarks=None
                    )

                # --------------------------------------------------
                # 11. Handle HOLD beneficiary
                # --------------------------------------------------

                elif beneficiary_next_status == "hold":

                    create_new_version(
                        main_beneficiary,

                        beneficiary_status="hold",
                        reason=data.get("reason"),

                        remarks=data.get("live_check_remarks"),
                        last_live_check_date=parse_frontend_date(
                            data.get("last_live_check_date")
                        ),
                        live_check_remarks=data.get("live_check_remarks")
                    )

                # --------------------------------------------------
                # 12. Handle normal increment / decrement
                # --------------------------------------------------

                elif increment_date or decrement_date:

                    new_payable_amount = (
                            safe_decimal(main_beneficiary.payable_amount)
                            + main_increment_amount
                            - main_decrement_amount
                    )

                    create_new_version(
                        main_beneficiary,

                        increment_amount=(
                            round_three(main_increment_amount)
                            if increment_date else None
                        ),
                        increment_date=increment_date,

                        decrement_amount=(
                            round_three(main_decrement_amount)
                            if decrement_date else None
                        ),
                        decrement_date=decrement_date,

                        payable_amount=new_payable_amount
                    )

                else:
                    return "No valid beneficiary update provided"

            return "Success"

        except ValueError as e:
            return str(e)
    # def update_payment_by_association(self, user, data):
    #     try:
    #         association_id = extract_uuid(data["association_id"])
    #         payment_process_ids = data["payment_process_ids"]
    #
    #         increment_percent = safe_decimal(data["increment"]) if "increment" in data else 0
    #         decrement_percent = safe_decimal(data["decrement"]) if "decrement" in data else 0
    #
    #         increment_effective_date = data["increment_date"]
    #         decrement_effective_date = data["decrement_date"]
    #
    #         current_date = date.today()
    #
    #         def month_difference(start_date, end_date):
    #             return (end_date.year - start_date.year) * 12 + (end_date.month - start_date.month)
    #
    #         for payment_process_id in payment_process_ids:
    #             process_id = extract_uuid(payment_process_id)
    #
    #             payment_process_instance = WorkforceEisPaymentProcess.objects.filter(
    #                 id=process_id
    #             ).first()
    #
    #             if not payment_process_instance:
    #                 continue
    #
    #             last_payment= WorkforceEisPaymentDisbursementStage.objects.filter(beneficiary_id=payment_process_instance.beneficiary_id, is_deleted=False).order_by("-year", "-month_index").first()
    #             base_amount = safe_decimal(payment_process_instance.payable_amount)
    #
    #             increment_amount = base_amount * (increment_percent / 100)
    #             decrement_amount = base_amount * (decrement_percent / 100)
    #
    #             if last_payment is None:
    #                 increment_months= 1
    #                 decrement_months= 1
    #             else:
    #                 last_payment_date = (
    #                     date(last_payment.year, last_payment.month_index, 1)
    #                     if last_payment else None
    #                 )
    #
    #
    #                 # convert string to date if needed
    #                 inc_date = datetime.strptime(increment_effective_date,
    #                                              "%Y-%m-%d").date() if increment_effective_date != "" else None
    #                 dec_date = datetime.strptime(decrement_effective_date,
    #                                              "%Y-%m-%d").date() if decrement_effective_date != "" else None
    #
    #                 # months calculation
    #                 current_date= last_payment_date
    #                 increment_months = max(month_difference(inc_date, current_date), 0) if inc_date is not None else 0  # calculate upto previous month becouse current months payable is already incremented
    #                 decrement_months = max(month_difference(dec_date, current_date), 0) if dec_date is not None else 0
    #
    #                 # arrear calculations
    #                 arrear_increment = round_three(increment_months * increment_amount) if increment_months != 0 else round_three(increment_amount)
    #                 arrear_decrement = round_three(decrement_months * decrement_amount) if decrement_months != 0 else round_three(decrement_amount)
    #
    #                 if increment_months != 0 and decrement_months != 0:
    #                     payment_process_instance.arrear_amount = arrear_increment - arrear_decrement
    #                     payment_process_instance.arrear_payment_month = current_date.month  # because current month payment is already incremented payment. In advice need to calculate until prev month
    #                     payment_process_instance.arrear_payment_year = current_date.year
    #
    #             payment_process_instance.payable_amount = round_three(
    #                 safe_decimal(payment_process_instance.payable_amount) + increment_amount - decrement_amount)
    #
    #             try:
    #                 payment_process_instance.save(username=user.username)
    #             except Exception as e:
    #                 continue
    #         # payments= WorkforceEisPaymentProcess.objects.filter(workforce_application__employee_factory__all_association_id=association_id).exclude(beneficiary_status__in=["closed"])
    #         # today = date.today()
    #         # for payment in payments:
    #         #     payable_amount= payment.payable_amount
    #         #     payment.payable_amount = round_three(safe_decimal(payable_amount) + (safe_decimal(payable_amount) * (increment_percent/100)) - (safe_decimal(payable_amount) * (decrement_percent/100))) if increment_percent>0 or decrement_percent>0 else payable_amount
    #         #     payment.increment_amount = round_three(safe_decimal(payable_amount) * (increment_percent/100)) if increment_percent>0 else None
    #         #     payment.decrement_amount = round_three(safe_decimal(payable_amount) * (increment_percent/100)) if decrement_percent>0 else None
    #         #     payment.increment_date = today if increment_percent>0 else None
    #         #     payment.decrement_date = today if decrement_percent>0 else None
    #         #     try:
    #         #         payment.save(username=user.username)
    #         #     except Exception as e:
    #         #         continue
    #
    #     except Exception as e:
    #         return e

    def update_beneficiary_bank(self, user, data):

        # 1. Fetch Main Beneficiary
        main_beneficiary = WorkforceEisPaymentProcess.objects.filter(
            beneficiary_id=data.get("beneficiary_id"),
            status="active"
        ).first()

        main_beneficiary.status = "inactive"

        workforce_bank = Bank.objects.filter(id=data.get("bank_id")).first()

        new_main_row= copy.copy(main_beneficiary)
        new_main_row.pk = None
        new_main_row._state.adding = True
        new_main_row.bank = workforce_bank if workforce_bank else main_beneficiary.bank
        new_main_row.bank_account_no = data.get("bank_account_no")
        new_main_row.routing_number = data.get("routing_number")
        new_main_row.bank_account_holder_name = data.get("bank_account_holder_name")
        new_main_row.phone_number = data.get("phone_number")
        new_main_row.status = "active"

        try:
            new_main_row.save(username=user.username)
            main_beneficiary.save(username=user.username)
        except Exception as e:
            return e

    def calculate_arrear(self, payment_process_instance):
        workforce_application = payment_process_instance.workforce_application
        # ---------- Arrear Calculation ----------
        if workforce_application.application_type == "disabilityAssistance":
            doctor_json = json.loads(
                workforce_application.doctors_entry) if workforce_application.doctors_entry else None
            if doctor_json is None:
                return False
            accident_info_json = json.loads(
                workforce_application.employee_accident_info) if workforce_application.employee_accident_info else None
            if accident_info_json is None:
                return False

            calculation_start_date = accident_info_json.get("dateOfRejoining") if accident_info_json.get(
                "dateOfRejoining") else doctor_json.get("dateOfAssessment")
            calculation_start_date = datetime.strptime(calculation_start_date, "%Y-%m-%d").date() if isinstance(
                calculation_start_date, str) else calculation_start_date
        elif workforce_application.application_type == "financialAssistance":
            accident_info_json = json.loads(
                workforce_application.employee_accident_info) if workforce_application.employee_accident_info else None
            if accident_info_json is None:
                return False
            calculation_start_date = accident_info_json.get("dateOfDeath") if accident_info_json.get(
                "dateOfDeath") else None
            calculation_start_date = datetime.strptime(calculation_start_date, "%Y-%m-%d").date() if isinstance(
                calculation_start_date, str) else calculation_start_date
        else:
            return False

        today = date.today()

        # total months difference
        total_months = (today.year - calculation_start_date.year) * 12 + (
                today.month - calculation_start_date.month)

        # adjust if current day is less than start day (not a full month yet)
        if today.day < calculation_start_date.day:
            total_months = 1

        # remaining months after years
        months = total_months

        # quarters (each = 3 months)
        quarters = total_months // 3

        arrear_month = today.month
        arrear_year = today.year

        try:
            if payment_process_instance.eis_payment_type == "onetime":
                arrear_payment = round_three(payment_process_instance.eis_approved_amount)
            elif payment_process_instance.eis_payment_type == "installment":
                arrear_payment = round_three(payment_process_instance.payable_amount) * quarters
            else:
                arrear_payment = round_three(payment_process_instance.payable_amount) * months

            if today.month - 1 <= 0:
                return False
            else:
                payment_process_instance.arrear_amount = arrear_payment
                payment_process_instance.arrear_payment_month = today.month - 1
                payment_process_instance.arrear_payment_year = today.year
                payment_process_instance.save(username=self.user.username)
        except Exception as e:
            return e


    def update_payment_by_association(self, user, data):
        try:
            association_id = extract_uuid(data["association_id"])
            payment_process_ids = data["payment_process_ids"]

            increment_percent = safe_decimal(data["increment"]) if "increment" in data else 0
            decrement_percent = safe_decimal(data["decrement"]) if "decrement" in data else 0

            increment_effective_date = data["increment_date"]
            decrement_effective_date = data["decrement_date"]


            for payment_process_id in payment_process_ids:
                process_id = extract_uuid(payment_process_id)

                payment_process_instance = WorkforceEisPaymentProcess.objects.filter(
                    id=process_id
                ).first()

                base_amount = safe_decimal(payment_process_instance.payable_amount)

                increment_amount = base_amount * (increment_percent / 100)
                decrement_amount = base_amount * (decrement_percent / 100)


                # convert string to date if needed
                inc_date = datetime.strptime(increment_effective_date,
                                             "%Y-%m-%d").date() if increment_effective_date != "" else None
                dec_date = datetime.strptime(decrement_effective_date,
                                             "%Y-%m-%d").date() if decrement_effective_date != "" else None

                payment_process_instance.payable_amount = round_three(
                    safe_decimal(payment_process_instance.payable_amount) + increment_amount - decrement_amount)

                payment_process_instance.increment_date = inc_date
                payment_process_instance.decrement_date = dec_date
                payment_process_instance.increment_amount = round_three(increment_amount) if increment_percent>0 else None
                payment_process_instance.decrement_amount = round_three(decrement_amount) if decrement_percent>0 else None

                try:
                    payment_process_instance.save(username=user.username)
                except Exception as e:
                    continue
        except Exception as e:
            return e
