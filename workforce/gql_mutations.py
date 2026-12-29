from core.gql.gql_mutations.base_mutation import BaseMutation, BaseHistoryModelCreateMutationMixin
from graphql_jwt.mutations import JSONWebTokenMutation, mixins
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import ValidationError, PermissionDenied
from django.utils.translation import gettext as _
import base64
from core.models import User, InteractiveUser
from core.schema import OpenIMISMutation
from .apps import WorkforceConfig
from datetime import date, datetime
import json
import graphene
from .gql_types import *

from .models import Bank
from .services import live_check_verify_request_services
from .services.website_legal_guideline_services import WebsiteLegalGuidelineServices
from .services.workforce_association_user_map_services import WorkforceAssociationUserMapServices
from .services.workforce_eis_payment_services import safe_decimal
from .services.workforce_organization_services import WorkforceOrganizationServices
from .services.workforce_other_compensation_info_services import WorkforceOtherCompensationInfoServices
from .services.workforce_representative_services import WorkforceRepresentativeServices
from .services.workforce_organization_unit_services import WorkforceOrganizationUnitServices
from .services.workforce_organization_unit_designation_services import WorkforceOrganizationUnitDesignationServices
from .services.workforce_organization_employee_services import WorkforceOrganizationEmployeeServices
from .services.workforce_employer_services import WorkforceEmployerServices
from .services.workforce_office_services import WorkforceOfficeServices
from .services.workforce_factory_services import WorkforceFactoryServices
from .services.workforce_employee_services import WorkforceEmployeeServices
from .services.workforce_organization_employee_designation_services import \
    WorkforceOrganizationEmployeeDesignationServices
from .services.workforce_document_services import WorkforceDocumentServices
from .services.workforce_temp_document_services import WorkforceTempDocumentServices
from .services.bank_services import BankServices
from .services.workforce_employee_dependent_services import WorkforceEmployeeDependentServices
from .services.workforce_employee_designation_services import WorkforceEmployeeDesignationServices
from .services.workforce_employee_accident_services import WorkforceEmployeeAccidentServices
from .services.workforce_employee_account_info_services import WorkforceEmployeeAccountInfoServices
from .services.workforce_application_services import WorkforceApplicationServices
from .services.workforce_document_type_services import WorkforceDocumentTypeServices
from .services.workforce_document_map_services import WorkforceDocumentMapServices
from .services.workforce_user_services import WorkforceUserServices
from .services.workforce_otp_services import WorkforceOtpServices
from .services.workforce_application_movement_services import WorkforceApplicationMovementServices
from .services.workforce_application_summary_services import WorkforceApplicationSummaryServices
from .services.workforce_application_summary_movement_services import WorkforceApplicationSummaryMovementServices
from .services.workforce_grant_money_services import WorkforceGrantMoneyServices
from .services.workforce_diseases_services import WorkforceDiseasesServices
from .services.workforce_education_services import WorkforceEducationServices
from .services.workforce_employee_banking_info_services import WorkforceEmployeeBankingInfoServices
from .services.workforce_factory_registration_services import WorkforceFactoryRegistrationServices
from .services.workforce_factory_registration_services import WorkforceFactoryRegistrationServices
from .services.workforce_application_bulk_movement_services import WorkforceApplicationBulkMovementServices
from .services.update_interactive_user_services import UpdateInteractiveUserServices
from .services.workforce_all_association_services import WorkforceAllAssociationServices
from .services.workforce_committee_services import WorkforceCommitteeServices
from .services.workforce_committee_association_map_services import WorkforceCommitteeAssociationMapServices
from .services.workforce_committee_user_services import WorkforceCommitteeUserServices
from .services.workforce_committee_user_map_services import WorkforceCommitteeUserMapServices
from .services.workforce_notification_services import WorkforceNotificationServices
from .services.workforce_committee_bank_advice_map_services import WorkforceCommitteeBankAdviceMapServices
from .services.SendConfirmationLnkServices import SendConfirmationLnkServices
from .services.train_beneficiary_photo_services import TrainBeneficiaryPhotoServices
from workforce.services.live_check_verify_request_services import LiveCheckVerifyRequestServices

from .gql_queries import (
    WorkforceInteractiveUserGQLType
)
from .services.helper_service import generate_beneficiary_id
mutation_module = "workforce"


def auth_permission_validation(failure_message, required_permission, call_type, service_instance, user, data):
    """
    Validates user authentication and permissions, processes data, and calls the service method.

    :param failure_message: Error message to return on failure.
    :param required_permission: Permissions required for the action.
    :param call_type: Type of function to call.
    :param service_instance: Instance of the service to call.
    :param user: User performing the action.
    :param data: Data to process.
    :return: None or an error dictionary.
    """
    try:
        if isinstance(user, AnonymousUser) or not user.id:
            raise ValidationError(_("mutation.authentication_required"))

        if not user.has_perms(required_permission):
            raise PermissionDenied(_("unauthorized"))

        processed_data = {k: v for k, v in data.items() if k not in [
            "client_mutation_id", "client_mutation_label"]}
        if data.get('client_mutation_id') and data.get('client_mutation_id') != '':
            processed_data['json_ext'] = {
                'client_mutation_id': data.get('client_mutation_id')}

        if call_type == 'create':
            return service_instance.create(processed_data)
        if call_type == 'update':
            return service_instance.update(processed_data)
        if call_type == 'update_status':
            return service_instance.update_status(processed_data)
        if call_type == 'approve':
            return service_instance.approve(processed_data)
        if call_type == 'bulk_forward_to_doctors':
            return service_instance.bulk_forward_to_doctors(processed_data)
        if call_type == 'update_eligibility':
            return service_instance.update_eligibility(processed_data)
        return None
    except Exception as exc:
        return [{
            'message': _(failure_message),
            'detail': str(exc)
        }]


def no_auth_validation(failure_message, call_type, service_instance, data):
    try:

        processed_data = {k: v for k, v in data.items() if k not in [
            "client_mutation_id", "client_mutation_label"]}
        if data.get('client_mutation_id') and data.get('client_mutation_id') != '':
            processed_data['json_ext'] = {
                'client_mutation_id': data.get('client_mutation_id')}

        if call_type == 'create':
            return service_instance.create(processed_data)
        if call_type == 'update':
            return service_instance.update(processed_data)
        if call_type == 'update_status':
            return service_instance.update_status(processed_data)
        return None
    except Exception as exc:
        return [{
            'message': _(failure_message),
            'detail': str(exc)
        }]


class CreateWorkforceRepresentativeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceRepresentativeMutation"

    class Input(WorkforceRepresentativeInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_representative"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceRepresentativeServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceRepresentativeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceRepresentativeMutation"

    class Input(WorkforceRepresentativeInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_representative"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceRepresentativeServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceOrganizationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceOrganizationMutation"

    class Input(WorkforceOrganizationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_organization"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOrganizationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceOrganizationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceOrganizationMutation"

    class Input(WorkforceOrganizationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_organization"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOrganizationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceOrganizationUnitMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceOrganizationUnitMutation"

    class Input(WorkforceOrganizationUnitInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_organization_unit"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOrganizationUnitServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceOrganizationUnitMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceOrganizationUnitMutation"

    class Input(WorkforceOrganizationUnitInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_organization_unit"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOrganizationUnitServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceOrganizationUnitDesignationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceOrganizationUnitDesignationMutation"

    class Input(WorkforceOrganizationUnitDesignationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_organization_unit_designation"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOrganizationUnitDesignationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceOrganizationUnitDesignationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceOrganizationUnitDesignationMutation"

    class Input(WorkforceOrganizationUnitDesignationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_organization_unit_designation"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOrganizationUnitDesignationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceOrganizationEmployeeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceOrganizationEmployeeMutation"

    class Input(WorkforceOrganizationEmployeeInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_organization_employee"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOrganizationEmployeeServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceOrganizationEmployeeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceOrganizationEmployeeMutation"

    class Input(WorkforceOrganizationEmployeeInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_organization_employee"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOrganizationEmployeeServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceOrganizationEmployeeDesignationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceOrganizationEmployeeDesignationMutation"

    class Input(WorkforceOrganizationEmployeeDesignationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_organization_employee_designation"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOrganizationEmployeeDesignationServices(
            user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceOrganizationEmployeeDesignationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceOrganizationEmployeeDesignationMutation"

    class Input(WorkforceOrganizationEmployeeDesignationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_organization_employee_designation"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOrganizationEmployeeDesignationServices(
            user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceEmployerMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceEmployerMutation"

    class Input(WorkforceEmployerInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_employer"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployerServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceEmployerMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceEmployerMutation"

    class Input(WorkforceEmployerInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_employer"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployerServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceEmployerStatusMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceEmployerStatusMutation"

    class Input(WorkforceEmployerStatusInput):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_employer_status"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployerServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update_status',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceOfficeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceOfficeMutation"

    class Input(WorkforceOfficeInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_office"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOfficeServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceOfficeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceOfficeMutation"

    class Input(WorkforceOfficeInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_office"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOfficeServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceFactoryMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceFactoryMutation"

    class Input(WorkforceFactoryInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_factory"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceFactoryServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceFactoryMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceFactoryMutation"

    class Input(WorkforceFactoryInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_factory"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceFactoryServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceEmployeeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceEmployeeMutation"

    class Input(WorkforceEmployeeInputType):
        # workforce_employer_id = graphene.UUID()
        workforce_factory_id = graphene.UUID()
        # join_date = graphene.Date()
        # position = graphene.String()
        monthly_earning = graphene.String()
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_employee"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeServices(user)

        # workforce_employer_id = data.pop('workforce_employer_id')
        workforce_factory_id = data.get('workforce_factory_id')
        # join_date = data.pop('join_date')
        # position = data.pop('position')
        monthly_earning = data.get('monthly_earning')

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission='',
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        if result and isinstance(result, dict):
            # Check success flag
            if result.get("success") is True:  # Ensure success is True
                # Get the "data" field from result
                created_obj = result.get("data")

                if created_obj:  # Ensure created_obj is not None or empty
                    # Extract values with default fallback if necessary
                    employee_designation_service = WorkforceEmployeeDesignationServices(
                        user)

                    employee_designation_obj = {
                        # Safely get 'id', default to None if missing
                        "workforce_employee_id": created_obj.get('id', None),
                        # "workforce_company_id": workforce_employer_id,
                        "workforce_factory_id": workforce_factory_id,
                        # "join_date": join_date,
                        "monthly_salary": monthly_earning,  # Safely get 'monthly_earning'
                        # "position": position,  # Safely get 'position'
                    }

                    # Proceed with creating the employee designation
                    d_created_obj = employee_designation_service.create(
                        employee_designation_obj)

        return result


class UpdateWorkforceEmployeeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceEmployeeMutation"

    class Input(WorkforceEmployeeInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_employee"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission='',
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceDocumentMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceDocumentMutation"

    class Input(WorkforceDocumentInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_document"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceDocumentServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceDocumentMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceDocumentsMutation"

    class Input(WorkforceDocumentInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_document"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceDocumentServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=None,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpsertWorkforceTempDocumentMutation(BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpsertWorkforceTempDocumentMutation"

    class Input(WorkforceTempDocumentInputType):
        pass

    @classmethod
    def _validate_mutation(cls, user, **data):
        if isinstance(user, AnonymousUser) or not user.id:
            raise PermissionDenied(_("mutation.authentication_required"))

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_upsert_workforce_temp_document"
        try:
            processed_data = {
                k: v for k, v in data.items()
                if k not in ["client_mutation_id", "client_mutation_label"]
            }
            service_instance = WorkforceTempDocumentServices(user)
            return service_instance.upsert(processed_data)
        except Exception as exc:
            return [{
                "message": _(failure_message),
                "detail": str(exc),
            }]


class DeleteWorkforceTempDocumentMutation(BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "DeleteWorkforceTempDocumentMutation"

    class Input(DeleteWorkforceTempDocumentInputType):
        pass

    @classmethod
    def _validate_mutation(cls, user, **data):
        if isinstance(user, AnonymousUser) or not user.id:
            raise PermissionDenied(_("mutation.authentication_required"))

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_delete_workforce_temp_document"
        try:
            processed_data = {
                k: v for k, v in data.items()
                if k not in ["client_mutation_id", "client_mutation_label"]
            }
            service_instance = WorkforceTempDocumentServices(user)
            return service_instance.delete_temp(processed_data)
        except Exception as exc:
            return [{
                "message": _(failure_message),
                "detail": str(exc),
            }]

class CreateWorkforceDocumentVerifyMutation(BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceDocumentVerifyMutation"

    # Uses the input type you created
    class Input(WorkforceLiveCheckRequestInputType):
        pass

    @classmethod
    def _validate_mutation(cls, user, **data):
        # Override to allow unauthenticated callers
        pass

    @classmethod
    def _mutate(cls, user, **kwargs):
        failure_message = "workforce.mutation.failed_to_process_live_check_request"
        # 1. Provide safe fallback User instance if unauthenticated
        acting_user = (
            user
            if user and getattr(user, "is_authenticated", False)
            else (User.objects.filter(i_user__isnull=False).first() or User.objects.first())
        )
        service_instance = LiveCheckVerifyRequestServices(acting_user)
        # 2. Extract Relay client mutation input payload
        payload = kwargs.get("input") if "input" in kwargs else kwargs
        # 3. Use no_auth_validation to bypass auth checks
        result = no_auth_validation(
            failure_message=failure_message,
            call_type="create",
            service_instance=service_instance,
            data=payload,
        )
        return result


class UpdateWorkforceDocumentVerifyMutation(BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceDocumentVerifyMutation"
    # Uses the input type you created
    class Input(WorkforceLiveCheckRequestInputType):
        pass
    @classmethod
    def _validate_mutation(cls, user, **data):
        # Override to allow unauthenticated callers
        pass
    @classmethod
    def _mutate(cls, user, **kwargs):
        failure_message = "workforce.mutation.failed_to_process_live_check_request"
        # 1. Provide safe fallback User instance if unauthenticated
        acting_user = (
            user
            if user and getattr(user, "is_authenticated", False)
            else (User.objects.filter(i_user__isnull=False).first() or User.objects.first())
        )
        service_instance = LiveCheckVerifyRequestServices(acting_user)
        # 2. Extract Relay client mutation input payload
        payload = kwargs.get("input") if "input" in kwargs else kwargs
        # 3. Use no_auth_validation to bypass auth checks
        result = no_auth_validation(
            failure_message=failure_message,
            call_type="update",
            service_instance=service_instance,
            data=payload,
        )
        return result

class CreateWorkforceBankMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateBankMutation"

    class Input(WorkforceBankInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_bank"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = BankServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceBankMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateBankMutation"

    class Input(WorkforceBankInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_bank"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = BankServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceEmployeeDependentMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceEmployeeDependentMutation"

    class Input(WorkforceEmployeeDependentInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_employee_dependent"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeDependentServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceEmployeeDependentMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceEmployeeDependentMutation"

    class Input(WorkforceEmployeeDependentInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_employee_dependent"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeDependentServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceEmployeeDesignationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceEmployeeDesignationMutation"

    class Input(WorkforceEmployeeDesignationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_employee_designation"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeDesignationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceEmployeeDesignationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceEmployeeDesignationMutation"

    class Input(WorkforceEmployeeDesignationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_employee_designation"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeDesignationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceEmployeeAccidentMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceEmployeeAccidentMutation"

    class Input(WorkforceEmployeeAccidentInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_employee_accident"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeAccidentServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceEmployeeAccidentMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceEmployeeAccidentMutation"

    class Input(WorkforceEmployeeAccidentInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_employee_designation"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeAccidentServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceEmployeeAccountInfoMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceEmployeeAccountInfoMutation"

    class Input(WorkforceEmployeeAccountInfoInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_employee_account_info"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeAccountInfoServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceEmployeeAccountInfoMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceEmployeeAccountInfoMutation"

    class Input(WorkforceEmployeeAccountInfoInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_employee_account_info"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeAccountInfoServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceApplicationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceApplicationMutation"

    class Input(WorkforceApplicationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_application"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceApplicationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission='',
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceApplicationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceApplicationMutation"

    class Input(WorkforceApplicationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_application"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceApplicationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission='',
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceDocumentTypeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceDocumentTypeMutation"

    class Input(WorkforceDocumentTypeInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_document_type"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceDocumentTypeServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceDocumentTypeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceDocumentTypeMutation"

    class Input(WorkforceDocumentTypeInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_document_type"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceDocumentTypeServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceDocumentMapMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceDocumentMapMutation"

    class Input(WorkforceDocumentMapInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_document_map"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceDocumentMapServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceDocumentMapMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceDocumentMapMutation"

    class Input(WorkforceDocumentMapInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_document_map"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceDocumentMapServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceUserMutation(mixins.ResolveMixin, JSONWebTokenMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceUserMutation"

    class Arguments:
        name_bn = graphene.String(required=True)
        first_name_en = graphene.String(required=True)
        last_name_en = graphene.String()
        nid = graphene.String(required=True)
        birth_certificate_no = graphene.String()
        phone_number = graphene.String(required=True)
        password = graphene.String(required=True)
        internal_id = graphene.String()
        status = graphene.String()

    internal_id = graphene.String()

    @classmethod
    def mutate(cls, root, info, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_user"
        service_instance = WorkforceUserServices()

        result = no_auth_validation(
            failure_message=failure_message,
            call_type='create',
            service_instance=service_instance,
            data=data
        )

        if isinstance(result, list):
            raise Exception(result[0]['message'] +
                            ": " + result[0].get('detail', ''))

        return cls(internal_id=result.get('internal_id'))


class UpdateWorkforceUserMutation(mixins.ResolveMixin, JSONWebTokenMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceUserMutation"

    class Arguments:
        name_bn = graphene.String(required=True)
        first_name_en = graphene.String(required=True)
        last_name_en = graphene.String()
        nid = graphene.String(required=True)
        phone_number = graphene.String(required=True)
        password = graphene.String(required=True)
        internal_id = graphene.String()
        status = graphene.String()

    internal_id = graphene.String()

    @classmethod
    def _mutate(cls, root, info, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_user"
        service_instance = WorkforceUserServices()

        result = no_auth_validation(
            failure_message=failure_message,
            call_type='update',
            service_instance=service_instance,
            data=data
        )

        if isinstance(result, list):
            raise Exception(result[0]['message'] +
                            ": " + result[0].get('detail', ''))

        return cls(internal_id=result.get('internal_id'))


class CreateWorkforceOtpMutation(mixins.ResolveMixin, graphene.Mutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceOtpMutation"

    class Arguments:
        name_bn = graphene.String(required=True)
        first_name_en = graphene.String(required=True)
        last_name_en = graphene.String()
        nid = graphene.String()
        birth_certificate_no = graphene.String()
        phone_number = graphene.String(required=True)
        otp = graphene.String()
        creation_date = graphene.String()
        expiry_date = graphene.String()
        attempts = graphene.Int()
        internal_id = graphene.String()
        status = graphene.String()

    internal_id = graphene.String()
    message= graphene.String()
    error= graphene.String()
    code= graphene.String()

    @classmethod
    def mutate(cls, root, info, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_otp"
        service_instance = WorkforceOtpServices()

        result = no_auth_validation(
            failure_message=failure_message,
            call_type='create',
            service_instance=service_instance,
            data=data
        )

        if isinstance(result, list):
            raise Exception(result[0]['message'] +
                            ": " + result[0].get('detail', ''))
            

        return result

class CreateWorkforceApplicationMovementMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceApplicationMovementMutation"

    class Input(WorkforceApplicationMovementInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_application_movement"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceApplicationMovementServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=None,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceApplicationMovementMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceApplicationMovementMutation"

    class Input(WorkforceApplicationMovementInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_application_movement"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceApplicationMovementServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=None,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class WorkforceApplicationBulkUpdateMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "WorkforceApplicationBulkUpdateMutation"

    class Input(OpenIMISMutation.Input):
        applications = graphene.List(WorkforceApplicationBulkUpdateInputType, required=True)

    @classmethod
    def _mutate(cls, user, **data):
        applications_data = data.get("applications", [])
        if not applications_data:
            raise ValidationError("No applications provided for bulk update.")

        bulk_status = applications_data[0].get("status")
        app_ids = [app.get("id") for app in applications_data if app.get("id")]
        results = []

        if bulk_status == "forward_to_doctor":
            try:
                from workforce.services.workforce_application_bulk_movement_services import (
                    WorkforceApplicationBulkMovementServices,
                )
                service_instance = WorkforceApplicationBulkMovementServices(user)
                summary = auth_permission_validation(
                    failure_message="workforce.mutation.failed_to_bulk_forward",
                    required_permission=None,
                    call_type="bulk_forward_to_doctors",
                    service_instance=service_instance,
                    user=user,
                    data={"application_ids": app_ids, "action": bulk_status, "requesting_user": user},
                )
                results.append({"bulk_forward_summary": summary})
            except Exception as e:
                raise ValidationError([f"Bulk forward failed: {e}"])
        else:
            raise ValidationError(f"Unsupported bulk action: {bulk_status}")

        return results


class CreateWorkforceApplicationSummaryMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceApplicationSummaryMutation"

    class Input(WorkforceApplicationSummaryInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_application_summary"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceApplicationSummaryServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceApplicationSummaryMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceApplicationSummaryMutation"

    class Input(WorkforceApplicationSummaryInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_application_summary"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceApplicationSummaryServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceApplicationSummaryMovementMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceApplicationSummaryMovementMutation"

    class Input(WorkforceApplicationSummaryMovementInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_application_summary_movement"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceApplicationSummaryMovementServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceApplicationSummaryMovementMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceApplicationSummaryMovementMutation"

    class Input(WorkforceApplicationSummaryMovementInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_application_summary_movement"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceApplicationSummaryMovementServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceGrantMoneyMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceGrantMoneyMutation"

    class Input(WorkforceGrantMoneyInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_grant_money"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceGrantMoneyServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceGrantMoneyMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceGrantMoneyMutation"

    class Input(WorkforceGrantMoneyInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_grant_money"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceGrantMoneyServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceDiseasesMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceDiseaseMutation"

    class Input(WorkforceDiseasesInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_diseases"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceDiseasesServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceDiseasesMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceDiseasesMutation"

    class Input(WorkforceDiseasesInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_diseases"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceDiseasesServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission=required_permission,
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceEducationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceEducationMutation"

    class Input(WorkforceEducationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_education"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEducationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceEducationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceEducationMutation"

    class Input(WorkforceEducationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_education"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEducationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceEmployeeBankingInfoMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceEmployeeBankingInfoMutation"

    class Input(WorkforceEmployeeBankingInfoInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_employee_banking_info"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeBankingInfoServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceEmployeeBankingInfoMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceEmployeeBankingInfoMutation"

    class Input(WorkforceEmployeeBankingInfoInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_employee_banking_info"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceEmployeeBankingInfoServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceFactoryRegistrationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceFactoryRegistrationMutation"

    class Input(WorkforceFactoryRegistrationInputType):
        pass

    @classmethod
    def mutate(cls, root, info, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_factory_registration"
        service_instance = WorkforceFactoryRegistrationServices()

        # Unpack ClientIDMutation wrapper
        payload = data.get('input') if 'input' in data else data

        result = no_auth_validation(
            failure_message=failure_message,
            call_type='create',
            service_instance=service_instance,
            data=payload
        )

        return result


class UpdateWorkforceFactoryRegistrationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceFactoryRegistrationMutation"

    class Input(WorkforceFactoryRegistrationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        from workforce.models import WorkforceFactoryRegistration
        failure_message = "workforce.mutation.failed_to_update_workforce_factory_registration"
        try:
            if isinstance(user, AnonymousUser) or not user.id:
                raise ValidationError(_("mutation.authentication_required"))
            obj = WorkforceFactoryRegistration.objects.filter(
                id=data.get('id')).first()
            if not obj:
                raise ValidationError(_("Object does not exist"))
            for k, v in data.items():
                if k != 'id' and v is not None:
                    setattr(obj, k, v)
            obj.save(username=user.username)
            return {"success": True, "data": {"id": str(obj.id)}}
        except Exception as exc:
            return [{
                'message': _(failure_message),
                'detail': str(exc)
            }]


class ApprovalWorkforceFactoryRegistrationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "ApprovalWorkforceFactoryRegistrationMutation"

    class Input(WorkforceFactoryRegistrationApprovalInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_approve_workforce_factory_registration"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceFactoryRegistrationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='approve',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceDependentEligibilityMutation(graphene.Mutation):
    class Arguments:
        workforce_application_id = graphene.String(required=True)

    status = graphene.String()
    data = graphene.Field(lambda: graphene.JSONString)
    message = graphene.String()

    @classmethod
    def mutate(cls, root, info, workforce_application_id):
        user = info.context.user if hasattr(info.context, 'user') else None
        service_instance = WorkforceEmployeeDependentServices(user)
        update_eligibility = service_instance.update_eligibility(workforce_application_id)
        message= ""
        if update_eligibility["status"]:
            status = "success"
            response_data = {
                "id": str(workforce_application_id),
                "user_id": str(user.id) if user else None
            }
            message = "Update Successfully"
        else:
            status = "error"
            response_data = {
                "id": str(workforce_application_id),
                "user_id": str(user.id) if user else None
            }
            message = update_eligibility["error"]

        return UpdateWorkforceDependentEligibilityMutation(
            status=status,
            data=response_data,
            message=message
        )


class UpdateWorkforceInteractiveUserMutation(graphene.Mutation):
    class Arguments:
        id = graphene.String(required=True)
        last_name = graphene.String(required=False)
        other_names = graphene.String(required=False)
        phone = graphene.String(required=False)
        email_id = graphene.String(required=False)

    success = graphene.Boolean()
    user = graphene.Field(WorkforceInteractiveUserGQLType)
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        service_instance = UpdateInteractiveUserServices()
        try:
            updated_user = service_instance.update(data)
            return UpdateWorkforceInteractiveUserMutation(success=True, user=updated_user, errors=[])
        except InteractiveUser.DoesNotExist:
            return UpdateWorkforceInteractiveUserMutation(success=False, user=None, errors=["InteractiveUser not found"])
        except Exception as e:
            return UpdateWorkforceInteractiveUserMutation(success=False, user=None, errors=[str(e)])



class TestWorkforcePaymentMutation(graphene.Mutation):
    class Arguments:
        workforce_application_id = graphene.String(required=True)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceApplication
        user = info.context.user if hasattr(info.context, 'user') else None
        workforce_application= WorkforceApplication.objects.get(id=data["workforce_application_id"])
        try:
            service_instance = WorkforceEmployeeDependentServices(user)
            service_instance.calculate_eis_amount(data["workforce_application_id"], workforce_application.application_type)
            return TestWorkforcePaymentMutation(success=True, errors=[])
        except InteractiveUser.DoesNotExist:
            return TestWorkforcePaymentMutation(success=False, errors=["Application not found"])
        except Exception as e:
            return TestWorkforcePaymentMutation(success=False, errors=[str(e)])


class CreateWorkforceEisPaymentProcessMutation(graphene.Mutation):
    class Arguments:
        workforce_application_ids = graphene.List(graphene.String)
        recall= graphene.String()
        month = graphene.String()
        year = graphene.String()

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceApplication
        from workforce.models import WorkforceEisPaymentProcess
        from workforce.models import WorkforceEmployeeDependent
        from workforce.services.workforce_employee_dependent_services import WorkforceEmployeeDependentServices
        from workforce.services.workforce_eis_payment_services import WorkforceEisPaymentServices
        try:
            workforce_application_ids= data["workforce_application_ids"]
            for workforce_application_id in workforce_application_ids:
                association_id_q= WorkforceApplication.objects.filter(id=workforce_application_id).first()
                association_id= association_id_q.employee_factory.all_association_id
                count_of_distinct_application = (
                    WorkforceEisPaymentProcess.objects.filter(workforce_application__employee_factory__all_association_id=association_id)
                    .values("workforce_application_id")
                    .distinct()
                    .count()
                )
                count_of_distinct_application+=1
                old_instance= WorkforceEisPaymentProcess.objects.filter(workforce_application_id=workforce_application_id).first()
                old_beneficiary_id= old_instance.beneficiary_id if old_instance else None
                user = info.context.user if hasattr(info.context, 'user') else None
                workforce_application = WorkforceApplication.objects.get(id=workforce_application_id)
                if workforce_application.application_type == "disabilityAssistance":
                    if ("recall" in data and data["recall"] == "yes") or not WorkforceEisPaymentProcess.objects.filter(
                            workforce_application_id=workforce_application_id
                    ).exists():
                        WorkforceEisPaymentProcess.objects.filter(
                                    workforce_application_id=workforce_application_id
                            ).delete()
                        service = WorkforceEmployeeDependentServices(user)
                        service.calculate_eis_amount(
                            workforce_application_id,
                            workforce_application.application_type
                        )
                    WorkforceEisPaymentServices.create_payment_schedule(user, workforce_application_id, count_of_distinct_application, old_beneficiary_id)

                if workforce_application.application_type == "financialAssistance":
                    if ("recall" in data and data["recall"]=="yes") or not WorkforceEisPaymentProcess.objects.filter(
                            workforce_application_id=workforce_application_id
                    ).exists():
                        service = WorkforceEmployeeDependentServices(user)
                        service.calculate_eis_amount(
                            workforce_application_id,
                            workforce_application.application_type
                        )
                        WorkforceEisPaymentProcess.objects.filter(
                            workforce_application_id=workforce_application_id).delete()
                        WorkforceEisPaymentServices.create_payment_schedule(user, workforce_application_id, count_of_distinct_application, old_beneficiary_id)
                    else:
                        WorkforceEisPaymentServices.create_payment_schedule(user, workforce_application_id, count_of_distinct_application, old_beneficiary_id)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class CreateWorkforceAllAssociationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceAllAssociationMutation"

    class Input(WorkforceAllAssociationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_all_association"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceAllAssociationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceAllAssociationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceAllAssociationMutation"

    class Input(WorkforceAllAssociationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_all_association"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceAllAssociationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceOtherCompensationInfoMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceOtherCompensationInfoMutation"

    class Input(WorkforceOtherCompensationInfoInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_other_compensation_info"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOtherCompensationInfoServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceOtherCompensationInfoMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceOtherCompensationInfoMutation"

    class Input(WorkforceOtherCompensationInfoInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_other_compensation_info"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceOtherCompensationInfoServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result



class UpdateWorkforceEisPaymentProcessPaymentTypeMutation(graphene.Mutation):
    class Arguments:
        beneficiary_id = graphene.String(required=True)
        payment_type = graphene.String(required=True)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceApplication
        from workforce.models import WorkforceEisPaymentProcess
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            payment_processes = WorkforceEisPaymentProcess.objects.filter(beneficiary_id= data["beneficiary_id"])
            for payment_process in payment_processes:
                if data["payment_type"]== "onetime":
                    payment_process.onetime_amount = payment_process.eis_approved_amount
                    payment_process.payable_amount = payment_process.eis_approved_amount
                    payment_process.payment_type_remarks= f"The beneficiary will get One-time payment of {payment_process.eis_approved_amount:.2f}"
                    payment_process.eis_payment_type= data["payment_type"]
                elif data["payment_type"]== "installment":
                    payment_process.trimonthly_amount = safe_decimal(payment_process.eis_approved_amount)/3
                    payment_process.payable_amount = safe_decimal(payment_process.eis_approved_amount)/3
                    #payment_process.payment_type_remarks = f"The beneficiary will get Tri-monthly payment of {(payment_process.eis_monthly_amount*3):.2f}"
                    #murad vai told me to change this to total amount
                    payment_process.payment_type_remarks = f"The beneficiary will get Tri-monthly payment of {safe_decimal(payment_process.eis_approved_amount)/3 :.2f}"
                    payment_process.eis_payment_type = data["payment_type"]
                else:
                    payment_process.eis_payment_type = data["payment_type"]
                    payment_process.payment_type_remarks = None
                    payment_process.onetime_amount = None
                    payment_process.trimonthly_amount = None
                try:
                    payment_process.save(username=user.username)
                except Exception as e:
                    continue
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class UpdateWorkforceEisPaymentProcessApprovalMutation(graphene.Mutation):
    class Arguments:
        beneficiary_id = graphene.String(required=True)
        approved = graphene.String(required=True)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceEisPaymentProcess
        from workforce.services.workforce_eis_payment_services import WorkforceEisPaymentServices
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            WorkforceEisPaymentProcess.objects.filter(beneficiary_id= data["beneficiary_id"]).update(approved=data["approved"], approval_date= date.today())

            payment_process_instance= WorkforceEisPaymentProcess.objects.filter(beneficiary_id= data["beneficiary_id"], status="active").first()
            service_instance = WorkforceEisPaymentServices(user)
            # service_instance.calculate_arrear(payment_process_instance)

            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class UpdateWorkforceEisBeneficiaryMutation(graphene.Mutation):
    class Arguments:
        beneficiary_id = graphene.String(required=True)
        increment_amount= graphene.String()
        increment_date= graphene.String()
        decrement_amount= graphene.String()
        decrement_date= graphene.String()
        status= graphene.String()
        beneficiary_status= graphene.String()
        reason = graphene.String()
        remarks = graphene.String()
        remarriage_or_death_date = graphene.String()
        last_live_check_date= graphene.String()
        live_check_remarks = graphene.String()
        other_beneficiary_data= graphene.String()

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceEisPaymentProcess
        from workforce.services.workforce_eis_payment_services import WorkforceEisPaymentServices
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            service= WorkforceEisPaymentServices(user)
            service.update_beneficiary(user, data)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class CreateWorkforceEisPaymentStageMutation(graphene.Mutation):
    class Arguments:
        workforceEisPaymentProcessIdIn = graphene.List(graphene.String)
        month = graphene.String()
        year = graphene.String()

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.services.workforce_eis_payment_disbursement_stage_services import WorkforceEisPaymentDisbursementStageServices
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            service= WorkforceEisPaymentDisbursementStageServices(user)
            service.create_payment_stage(user, data)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])

class DeleteWorkforceEisPaymentStageMutation(graphene.Mutation):
    class Arguments:
        workforceEisPaymentStageIdIn = graphene.List(graphene.String)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.services.workforce_eis_payment_disbursement_stage_services import WorkforceEisPaymentDisbursementStageServices
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            service= WorkforceEisPaymentDisbursementStageServices(user)
            service.delete_payment_stage(user, data)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class CreateWorkforceEisPaymentDisbursementMutation(graphene.Mutation):
    class Arguments:
        workforceEisPaymentStageIdIn = graphene.List(graphene.String)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceEisPaymentDisbursementStage
        from workforce.services.workforce_eis_payment_disbursement_services import WorkforceEisPaymentDisbursementServices
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            service= WorkforceEisPaymentDisbursementServices(user)
            service.create_payment_disbursement(user, data)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class UpdateWorkforceEisPaymentByAssociationMutation(graphene.Mutation):
    class Arguments:
        association_id = graphene.String(required=True)
        payment_process_ids= graphene.List(graphene.String)
        increment = graphene.String(required=True)
        decrement = graphene.String(required=True)
        increment_date= graphene.String(required=True)
        decrement_date= graphene.String(required=True)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceEisPaymentProcess
        from workforce.services.workforce_eis_payment_services import WorkforceEisPaymentServices
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            service_instance= WorkforceEisPaymentServices(user)
            service_instance.update_payment_by_association(user, data)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])



class CreateWorkforceAssociationUserMapMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceAssociationUserMapMutation"

    class Input(WorkforceAssociationUserMapInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_association_user_map"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceAssociationUserMapServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceAssociationUserMapMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceAssociationUserMapMutation"

    class Input(WorkforceAssociationUserMapInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_association_user_map"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceAssociationUserMapServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class DeleteWorkforceAssociationUserMapMutation(graphene.Mutation):
    class Arguments:
        map_id = graphene.String(required=True)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceAssociationUserMap
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            WorkforceAssociationUserMap.objects.get(id=data["map_id"]).delete(username= user.username)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class CreateWorkforceEisBankAdviceMutation(graphene.Mutation):
    class Arguments:
        payment_disbursement_stage_ids = graphene.List(graphene.String)
        month= graphene.String()
        year= graphene.String()

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceEisPaymentDisbursementStage
        from workforce.services.workforce_eis_bank_advice_services import WorkforceEisBankAdviceServices
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            service= WorkforceEisBankAdviceServices(user)
            service.create_bank_advice(user, data)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class UpdateWorkforceEisBankAdviceMutation(graphene.Mutation):
    class Arguments:
        id = graphene.String()

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceEisBankAdvice
        from workforce.services.workforce_eis_bank_advice_services import WorkforceEisBankAdviceServices
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            service= WorkforceEisBankAdviceServices(user)
            service.update_confirmation(user, data)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class RevertWorkforceEisBankAdviceMutation(graphene.Mutation):
    class Arguments:
        id = graphene.String()

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceEisBankAdvice
        from workforce.services.workforce_eis_bank_advice_services import WorkforceEisBankAdviceServices
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            service= WorkforceEisBankAdviceServices(user)
            service.revert_confirmation(user, data)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class UpdateWorkforceEisBeneficiaryBankMutation(graphene.Mutation):
    class Arguments:
        beneficiary_id = graphene.String(required=True)
        bank_id= graphene.String()
        bank_account_holder_name= graphene.String()
        bank_account_no= graphene.String()
        phone_number= graphene.String()

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceEisPaymentProcess
        from workforce.services.workforce_eis_payment_services import WorkforceEisPaymentServices
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            service= WorkforceEisPaymentServices(user)
            service.update_beneficiary_bank(user, data)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class CreateWorkforceCommitteeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceCommitteeMutation"

    class Input(WorkforceCommitteeInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_committee"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceCommitteeServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceCommitteeMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceCommitteeMutation"

    class Input(WorkforceCommitteeInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_committee"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceCommitteeServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceCommitteeAssociationMapMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceCommitteeAssociationMapMutation"

    class Input(WorkforceCommitteeAssociationMapInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_committee_association_map"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceCommitteeAssociationMapServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceCommitteeAssociationMapMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceCommitteeAssociationMapMutation"

    class Input(WorkforceCommitteeAssociationMapInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_committee_association_map"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceCommitteeAssociationMapServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceCommitteeUserMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceCommitteeUserMutation"

    class Input(WorkforceCommitteeUserInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_committee_user"
        service_instance = WorkforceCommitteeUserServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceCommitteeUserMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceCommitteeUserMutation"

    class Input(WorkforceCommitteeUserInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_committee_user"
        service_instance = WorkforceCommitteeUserServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class CreateWorkforceCommitteeUserMapMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceCommitteeUserMapMutation"

    class Input(WorkforceCommitteeUserMapInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_committee_user_map"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceCommitteeUserMapServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceCommitteeUserMapMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceCommitteeUserMapMutation"

    class Input(WorkforceCommitteeUserMapInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_committee_user_map"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceCommitteeUserMapServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class DeleteWorkforceCommitteeUserMutation(graphene.Mutation):
    class Arguments:
        id = graphene.String(required=True)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceCommitteeUser
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            WorkforceCommitteeUser.objects.get(id=data["id"]).delete(username=user.username)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])

class CreateWorkforceCommitteeBankAdviceMapMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceCommitteeBankAdviceMapMutation"

    class Input(WorkforceCommitteeBankAdviceMapInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_committee_bank_advice_map"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceCommitteeBankAdviceMapServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceCommitteeBankAdviceMapMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceCommitteeBankAdviceMapMutation"

    class Input(WorkforceCommitteeBankAdviceMapInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_committee_bank_advice_map"
        required_permission = WorkforceConfig.gql_query_workforces_perms
        service_instance = WorkforceCommitteeBankAdviceMapServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class DeleteWorkforceCommitteeBankAdviceMapMutation(graphene.Mutation):
    class Arguments:
        id = graphene.String(required=True)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceCommitteeBankAdviceMap
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            WorkforceCommitteeBankAdviceMap.objects.get(id=data["id"]).delete(username=user.username)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class DeleteWorkforceCommitteeUserMapMutation(graphene.Mutation):
    class Arguments:
        id = graphene.String(required=True)

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceCommitteeUserMap
        from workforce.models import WorkforceCommittee
        from core.models.user import UserRole
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            user_map= WorkforceCommitteeUserMap.objects.get(id= data["id"])
            committee= WorkforceCommittee.objects.get(id=user_map.committee_id)
            role_id= committee.assigned_role_id
            UserRole.objects.filter(user_id= user_map.user_id, role_id=role_id).delete()
            user_map.delete(username=user.username)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class UpdateWorkforceCommitteeUserMapNoaSignatureMutation(graphene.Mutation):
    class Arguments:
        committee_id = graphene.String()
        map_id= graphene.String(required=True)
        is_noa_signature_user= graphene.Boolean()

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceCommitteeUserMap
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            committee_users= WorkforceCommitteeUserMap.objects.filter(committee_id= data["committee_id"])
            committee_users.update(is_noa_signature_user=False)
            user_map= WorkforceCommitteeUserMap.objects.get(id= data["map_id"])
            user_map.is_noa_signature_user = True
            user_map.save(username= user.username)
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class DeleteWorkforceCommitteeMutation(graphene.Mutation):
    class Arguments:
        id = graphene.String()

    success = graphene.Boolean()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceCommittee
        from core.models.user import UserRole
        from core.models.user import Role
        from core.models.user import RoleRight
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            committee= WorkforceCommittee.objects.get(id= data["id"])
            user_role= UserRole.objects.filter(id= committee.assigned_role_id)
            role_rights= RoleRight.objects.filter(role_id= committee.assigned_role_id)
            role_rights.delete()
            user_role.delete()
            committee.delete(username=user.username)
            Role.objects.filter(id=committee.assigned_role_id).delete()
            return cls(success=True, errors=[])
        except Exception as e:
            return cls(success=False, errors=[str(e)])


class CreateWorkforceNotificationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWorkforceNotificationMutation"

    class Input(WorkforceNotificationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_workforce_notification"
        service_instance = WorkforceNotificationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class UpdateWorkforceNotificationMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWorkforceNotificationMutation"

    class Input(WorkforceNotificationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_workforce_notification"
        service_instance = WorkforceNotificationServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission="",
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result


class SendSmsNotificationMutation(graphene.Mutation):
    class Arguments:
        message = graphene.String(required=True)
        phone_number= graphene.String(required=True)

    success = graphene.Boolean()
    message = graphene.String()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.services.workforce_sms_services import send_sms
        try:
            user = info.context.user if hasattr(info.context, 'user') else None
            send_sms(data["phone_number"], data["message"])
            return cls(success=True, message="SMS has been sent successfully to: "+data["phone_number"], errors=[])
        except Exception as e:
            return cls(success=False, message="Invalid Phone Number or something went wrong", errors=[str(e)])

class SendWorkforceConfirmationLinkMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateSendWorkforceConfirmationLinkMutation"

    class Input(WorkforceApplicationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_confirmation_link"
        required_permission = ""
        service_instance = SendConfirmationLnkServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission='',
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result

class CreateTrainBeneficiaryPhotoMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateTrainBeneficiaryPhotoMutation"

    class Input(WorkforceApplicationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **kwargs):
        failure_message = "workforce.mutation.failed_to_train_beneficiary_photo"
        required_permission = ""
        service_instance = TrainBeneficiaryPhotoServices()

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission='',
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=kwargs
        )

        return result

class UpdateTrainBeneficiaryPhotoMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateTrainBeneficiaryPhotoMutation"

    class Input(WorkforceApplicationInputType):
        pass

    @classmethod
    def _mutate(cls, user, **kwargs):
        failure_message = "workforce.mutation.failed_to_train_beneficiary_photo"
        required_permission = ""
        service_instance = TrainBeneficiaryPhotoServices()

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission='',
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=kwargs
        )

        return result


class CreateWebsiteLegalGuidelineMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "CreateWebsiteLegalGuidelineMutation"

    class Input(WebsiteLegalGuidelineInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_create_website_legal_guideline_document"
        required_permission = ""
        service_instance = WebsiteLegalGuidelineServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission='',
            call_type='create',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result

class UpdateWebsiteLegalGuidelineMutation(BaseHistoryModelCreateMutationMixin, BaseMutation):
    _mutation_module = mutation_module
    _mutation_class = "UpdateWebsiteLegalGuidelineMutation"

    class Input(WebsiteLegalGuidelineInputType):
        pass

    @classmethod
    def _mutate(cls, user, **data):
        failure_message = "workforce.mutation.failed_to_update_website_legal_guideline_document"
        required_permission = ""
        service_instance = WebsiteLegalGuidelineServices(user)

        result = auth_permission_validation(
            failure_message=failure_message,
            required_permission='',
            call_type='update',
            service_instance=service_instance,
            user=user,
            data=data
        )

        return result

class UserPaymentConfirmationMutation(graphene.Mutation):
    class Arguments:
        workforce_eis_payment_disbursement_stage_id= graphene.String()
        confirmation= graphene.Boolean()

    success = graphene.Boolean()
    message = graphene.String()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.services.workforce_sms_services import send_sms
        from workforce.models import WorkforceEisPaymentDisbursementStage
        user= InteractiveUser.objects.first()
        stage_instance= WorkforceEisPaymentDisbursementStage.objects.get(id= data["workforce_eis_payment_disbursement_stage_id"])
        try:
            if data["confirmation"]:
                try:
                    stage_instance.user_confirmed= True
                    stage_instance.save(username=user.login_name)
                except Exception as e:
                    print(e)
            else:
                try:
                    stage_instance.user_confirmed= False
                    stage_instance.save(username=user.login_name)
                except Exception as e:
                    print(e)
            return cls(success=True, message="Confirmation Successfull", errors=[])
        except Exception as e:
            return cls(success=False, message="Invalid Request", errors=[str(e)])


class ConfirmNoaMutation(graphene.Mutation):
    class Arguments:
        workforce_eis_payment_process_id= graphene.String()
        confirmation= graphene.Boolean()
        is_sms_sent= graphene.Boolean()

    success = graphene.Boolean()
    message = graphene.String()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.services.workforce_sms_services import send_sms
        from workforce.models import WorkforceEisPaymentProcess
        user= InteractiveUser.objects.first()
        process_instance= WorkforceEisPaymentProcess.objects.get(id= data["workforce_eis_payment_process_id"])
        try:
            if data["confirmation"]:
                try:
                    process_instance.noa_confirmed= True
                    process_instance.save(username=user.login_name)
                except Exception as e:
                    print(e)
            else:
                try:
                    process_instance.noa_confirmed= False
                    process_instance.save(username=user.login_name)
                except Exception as e:
                    print(e)

            if data["is_sms_sent"]:
                try:
                    process_instance.noa_sms_sent= True
                    process_instance.save(username=user.login_name)
                except Exception as e:
                    print(e)
            else:
                try:
                    process_instance.noa_sms_sent= False
                    process_instance.save(username=user.login_name)
                except Exception as e:
                    print(e)
            return cls(success=True, message="Confirmation Successfull", errors=[])
        except Exception as e:
            return cls(success=False, message="Invalid Request", errors=[str(e)])


class BlockNoaMutation(graphene.Mutation):
    class Arguments:
        workforce_eis_payment_process_id= graphene.String()
        is_blocked= graphene.Boolean()

    success = graphene.Boolean()
    message = graphene.String()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.services.workforce_sms_services import send_sms
        from workforce.models import WorkforceEisPaymentProcess
        user= InteractiveUser.objects.first()
        process_instance= WorkforceEisPaymentProcess.objects.get(id= data["workforce_eis_payment_process_id"])
        try:
            if data["is_blocked"]:
                try:
                    process_instance.noa_blocked= True
                    process_instance.save(username=user.login_name)
                except Exception as e:
                    print(e)
            else:
                try:
                    process_instance.noa_blocked= False
                    process_instance.save(username=user.login_name)
                except Exception as e:
                    print(e)
            return cls(success=True, message="NOA Download Blocking Successfull", errors=[])
        except Exception as e:
            return cls(success=False, message="Invalid Request", errors=[str(e)])

class MarkAllNotificationAsReadMutation(graphene.Mutation):
    class Arguments:
        user_id= graphene.String()

    success = graphene.Boolean()
    message = graphene.String()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from workforce.models import WorkforceNotification
        try:
            if data["user_id"]:
                try:
                    WorkforceNotification.objects.filter(user_id=data["user_id"]).update(is_read=True)
                except Exception as e:
                    return cls(success=False, message="Invalid Request", errors=[str(e)])

            return cls(success=True, message="NOA Download Blocking Successfull", errors=[])
        except Exception as e:
            return cls(success=False, message="Invalid Request", errors=[str(e)])


class UpdateWorkforceEisPaymentProcessLiveCheckMutation(graphene.Mutation):
    class Arguments:
        document_id = graphene.String(required=True)
        status = graphene.String(required=True)
        remarks = graphene.String(required=False)

    success = graphene.Boolean()
    message = graphene.String()
    beneficiary_id = graphene.String()
    errors = graphene.List(graphene.String)

    @classmethod
    def mutate(cls, root, info, **data):
        from datetime import date
        from workforce.models import WorkforceDocument, WorkforceEisPaymentProcess, WorkforceLiveCheckRequest

        try:
            doc_id = data.get("document_id")
            status = data.get("status")
            remarks = data.get("remarks")

            # 1. Fetch the WorkforceDocument
            document = WorkforceDocument.objects.filter(id=doc_id, is_deleted=False).first()
            if not document:
                return cls(
                    success=False,
                    message="Document not found",
                    beneficiary_id=None,
                    errors=[f"WorkforceDocument with id '{doc_id}' does not exist."]
                )

            # 2. Locate related WorkforceEisPaymentProcess record(s)
            payment_qs = WorkforceEisPaymentProcess.objects.filter(is_deleted=False)

            if document.workforce_dependent:
                payment_qs = payment_qs.filter(
                    workforce_application=document.workforce_application,
                    workforce_employee_dependent=document.workforce_dependent
                )
            elif document.workforce_application:
                payment_qs = payment_qs.filter(workforce_application=document.workforce_application)

            target_payment = payment_qs.first()

            # Fallback via WorkforceLiveCheckRequest if not directly linked
            if not target_payment:
                live_check = WorkforceLiveCheckRequest.objects.filter(
                    workforce_document=document,
                    is_deleted=False
                ).first()
                if live_check and live_check.beneficiary_id:
                    target_payment = WorkforceEisPaymentProcess.objects.filter(
                        beneficiary_id=live_check.beneficiary_id,
                        is_deleted=False
                    ).first()

            if not target_payment:
                return cls(
                    success=False,
                    message="Payment process record not found",
                    beneficiary_id=None,
                    errors=["No matching WorkforceEisPaymentProcess record found for this document."]
                )

            # 3. Prepare update fields
            update_fields = {
                "beneficiary_status": status,
                "last_live_check_date": date.today(),
            }
            if remarks:
                update_fields["live_check_remarks"] = remarks

            # 4. Perform update (using beneficiary_id if present to update all relevant records)
            if target_payment.beneficiary_id:
                WorkforceEisPaymentProcess.objects.filter(
                    beneficiary_id=target_payment.beneficiary_id,
                    is_deleted=False
                ).update(**update_fields)
            else:
                payment_qs.update(**update_fields)

            return cls(
                success=True,
                message="Workforce EIS payment process updated successfully.",
                beneficiary_id=target_payment.beneficiary_id,
                errors=[]
            )

        except Exception as e:
            return cls(
                success=False,
                message="Error updating payment process",
                beneficiary_id=None,
                errors=[str(e)]
            )