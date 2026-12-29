import graphene
from graphene_django import DjangoObjectType

from core.gql_queries import InteractiveUserGQLType
from .models import *
from core import prefix_filterset, ExtendedConnection
from location.schema import LocationGQLType
import django_filters
from graphql_relay.node.node import from_global_id


class WorkforceRepresentativeGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceRepresentative
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "type": ["exact"],
            "name_bn": ["exact"],
            "name_en": ["exact"],
            "address": ["exact"],
            "phone_number": ["exact", "icontains"],
            "email": ["exact"],
            "nid": ["exact"],
            "passport_no": ["exact"],
            "birth_date": ["exact"],
            "position": ["exact"],
            "status": ["exact"],
            **prefix_filterset("location__", LocationGQLType._meta.filter_fields),
            "related_user": ["exact"],
        }


class WorkforceOrganizationGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceOrganization
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "type": ["exact"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            "phone_number": ["exact", "icontains"],
            "email": ["exact", "icontains"],
            "address": ["icontains"],
            "status": ["exact", "isnull"],
            "parent_id": ["exact"],
            **prefix_filterset("location__", LocationGQLType._meta.filter_fields),
        }
        connection_class = ExtendedConnection


class WorkforceOrganizationEmployeeDesignationForUnitDesignationGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceOrganizationEmployeeDesignation
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "incharge_label": ["exact"],
            "status": ["exact"],
            "joining_date": ["exact"],
            "release_date": ["exact"],
            "employee_id": ["exact"]
        }
        connection_class = ExtendedConnection


class WorkforceOrganizationUnitDesignationForUnitGQLType(DjangoObjectType):
    employee_designations = graphene.List(
        WorkforceOrganizationEmployeeDesignationForUnitDesignationGQLType)
    active_employee_designation = graphene.List(
        WorkforceOrganizationEmployeeDesignationForUnitDesignationGQLType)

    class Meta:
        model = WorkforceOrganizationUnitDesignation
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            "status": ["exact", "isnull"],
            "parent": ["exact", "isnull"],
            "designation_level": ["exact"],
            "designation_sequence": ["exact"],
            **prefix_filterset("employee_designations__",
                               WorkforceOrganizationEmployeeDesignationForUnitDesignationGQLType._meta.filter_fields),
        }
        connection_class = ExtendedConnection

    def resolve_employee_designations(self, info, **kwargs):
        return WorkforceOrganizationEmployeeDesignation.objects.filter(designation_id=self.id).all()

    def resolve_active_employee_designation(self, info, **kwargs):
        return WorkforceOrganizationEmployeeDesignation.objects.filter(designation_id=self.id).filter(
            status="active").all()


class WorkforceOrganizationUnitGQLType(DjangoObjectType):
    unit_designations = graphene.List(
        WorkforceOrganizationUnitDesignationForUnitGQLType)

    class Meta:
        model = WorkforceOrganizationUnit
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            "phone_number": ["exact", "icontains"],
            "email": ["exact", "icontains"],
            "status": ["exact", "isnull"],
            "unit_level": ["exact"],
            "parent": ["exact"],
            **prefix_filterset("organization__", WorkforceOrganizationGQLType._meta.filter_fields),
            **prefix_filterset("unit_designations__",
                               WorkforceOrganizationUnitDesignationForUnitGQLType._meta.filter_fields),

        }
        connection_class = ExtendedConnection

    def resolve_unit_designations(self, info, **kwargs):
        return self.unit_designations.all()


class WorkforceOrganizationUnitDesignationGQLType(DjangoObjectType):
    employees = graphene.String()

    class Meta:
        model = WorkforceOrganizationUnitDesignation
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            "status": ["exact", "isnull"],
            "parent": ["exact", "isnull"],
            "designation_level": ["exact"],
            "designation_sequence": ["exact"],
            **prefix_filterset("organization__", WorkforceOrganizationGQLType._meta.filter_fields),
            **prefix_filterset("unit__", WorkforceOrganizationUnitGQLType._meta.filter_fields),
        }
        connection_class = ExtendedConnection

        def resolve_employees(self, info, **kwargs):
            return WorkforceOrganizationEmployeeDesignation.objects.filter(designation_id=self.id).all()


class WorkforceOrganizationEmployeeDesignationForEmployeeGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceOrganizationEmployeeDesignation
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "incharge_label": ["exact"],
            "status": ["exact"],
            "joining_date": ["exact"],
            "release_date": ["exact"],
            **prefix_filterset("designation__", WorkforceOrganizationUnitDesignationGQLType._meta.filter_fields),
        }
        connection_class = ExtendedConnection


class WorkforceOrganizationEmployeeGQLType(DjangoObjectType):
    designations = graphene.List(
        WorkforceOrganizationEmployeeDesignationForEmployeeGQLType)

    class Meta:
        model = WorkforceOrganizationEmployee
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            "gender": ["exact"],
            "address": ["exact", "icontains"],
            "phone_number": ["exact", "icontains"],
            "email": ["exact", "icontains"],
            "birth_date": ["exact"],
            "nid": ["exact"],
            "birth_certificate_no": ["exact"],
            "passport_no": ["exact"],
            "first_joining_date": ["exact"],
            "status": ["exact", "isnull"],
            "related_user": ["exact"],
            "association_id": ["exact"],
            "all_association_id": ["exact"],
            **prefix_filterset("location__", LocationGQLType._meta.filter_fields),
            **prefix_filterset("designations__",
                               WorkforceOrganizationEmployeeDesignationForEmployeeGQLType._meta.filter_fields),
        }
        connection_class = ExtendedConnection

    def resolve_designations(self, info, **kwargs):
        return self.designations.all()


class WorkforceOrganizationEmployeeDesignationGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceOrganizationEmployeeDesignation
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "incharge_label": ["exact"],
            "status": ["exact"],
            "joining_date": ["exact"],
            "release_date": ["exact"],
            **prefix_filterset("designation__", WorkforceOrganizationUnitDesignationGQLType._meta.filter_fields),
            **prefix_filterset("employee__", WorkforceOrganizationEmployeeGQLType._meta.filter_fields),
        }
        connection_class = ExtendedConnection


class WorkforceOfficeForEmployerGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceOffice
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            "address": ["exact", "icontains"],
            "phone_number": ["exact", "icontains"],
            "email": ["exact", "icontains"],
            "website": ["exact", "icontains"],
            "parent": ["exact"],
            "status": ["exact", "isnull"],
            **prefix_filterset("location__", LocationGQLType._meta.filter_fields),
            "workforce_representative": ["exact"],
            "is_same_company_representative": ["exact"],
        }
        connection_class = ExtendedConnection


class WorkforceFactoryForEmployerGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceFactory
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "employer_id": ["exact", "icontains"],
            "employer_id_lima": ["exact", "icontains"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            **prefix_filterset("location__", LocationGQLType._meta.filter_fields),
            "address": ["exact", "icontains"],
            "phone_number": ["exact", "icontains"],
            "email": ["exact", "icontains"],
            "website": ["exact", "icontains"],
            "status": ["exact", "isnull"],
            "workforce_representative": ["exact"],
            "all_association_id": ["exact"],
            "is_same_company_representative": ["exact"],
            "office_location_id": ["exact"],
        }
        connection_class = ExtendedConnection


class WorkforceEmployerGQLType(DjangoObjectType):
    office_count = graphene.Int()
    factory_count = graphene.Int()

    offices = graphene.List(WorkforceOfficeForEmployerGQLType)
    factories = graphene.List(WorkforceFactoryForEmployerGQLType)

    class Meta:
        model = WorkforceEmployer
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "employer_id": ["exact", "icontains"],
            "employer_id_lima": ["exact", "icontains"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            "address": ["exact", "icontains"],
            "phone_number": ["exact", "icontains"],
            "email": ["exact", "icontains"],
            "website": ["exact", "icontains"],
            "licence_type": ['exact'],
            "licence_number": ['exact'],
            "business_sector": ['exact'],
            "foundation_date": ['exact'],
            "association_name": ['exact'],
            "association_membership_number": ['exact'],
            "establishment_Name": ['exact'],
            "establishment_date": ['exact'],
            "status": ["exact", "isnull"],
            **prefix_filterset("location__", LocationGQLType._meta.filter_fields),
            "workforce_representative": ["exact"],
        }
        connection_class = ExtendedConnection

    def resolve_offices(self, info):
        return WorkforceOffice.objects.filter(workforce_employer=self.id).all()

    def resolve_factories(self, info):
        return WorkforceFactory.objects.filter(workforce_employer=self.id).all()

    def resolve_office_count(self, info):
        return WorkforceOffice.objects.filter(workforce_employer=self.id).count()

    def resolve_factory_count(self, info):
        return WorkforceFactory.objects.filter(workforce_employer=self.id).count()


class WorkforceOfficeGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceOffice
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "workforce_employer": ["exact"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            "address": ["exact", "icontains"],
            "phone_number": ["exact", "icontains"],
            "email": ["exact", "icontains"],
            "website": ["exact", "icontains"],
            "parent": ["exact"],
            "status": ["exact", "isnull"],
            **prefix_filterset("location__", LocationGQLType._meta.filter_fields),
            "workforce_representative": ["exact"],
            "is_same_company_representative": ["exact"],
        }
        connection_class = ExtendedConnection


class WorkforceFactoryGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceFactory
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "workforce_employer_id": ["exact"],
            "employer_id": ["exact", "icontains"],
            "employer_id_lima": ["exact", "icontains"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            "group_name": ["exact", "icontains"],
            "license_type": ["exact", "icontains"],
            **prefix_filterset("location__", LocationGQLType._meta.filter_fields),
            **prefix_filterset("office_location__", LocationGQLType._meta.filter_fields),
            **prefix_filterset("workforce_representative__", WorkforceRepresentativeGQLType._meta.filter_fields),
            "address": ["exact", "icontains"],
            "office_address": ["exact", "icontains"],
            "phone_number": ["exact", "icontains"],
            "future_date": ["exact", "icontains"],
            "date_of_eis_incorporation": ["exact", "icontains"],
            "date_of_factory_establishment": ["exact", "icontains"],
            "membership_no": ["exact", "icontains"],
            "business_sector": ["exact", "icontains"],
            "license_no": ["exact", "icontains"],
            "lima_registration_number": ["exact", "icontains"],
            "approximate_number_of_employee": ["exact", "icontains"],
            "email": ["exact", "icontains"],
            "website": ["exact", "icontains"],
            "status": ["exact", "isnull"],
            "workforce_representative_id": ["exact"],
            "association_type": ["exact"],
            "is_same_company_representative": ["exact"],
            "registration_date": ["exact"],
            "registration_expiry_date": ["exact"]
        }
        connection_class = ExtendedConnection


class WorkforceEmployeeGQLType(DjangoObjectType):
    join_date = graphene.String()
    resignation_date = graphene.String()
    resignation_reason = graphene.String()
    monthly_salary = graphene.String()
    position = graphene.String()
    workforce_company_id = graphene.String()
    workforce_factory_id = graphene.String()
    workforce_office_id = graphene.String()

    class Meta:
        model = WorkforceEmployee
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "employee_id": ["exact"],
            "employee_id_lima": ["exact"],
            "workforce_factory_id": ["exact"],
            "insurance_number": ["exact"],
            "employee_type": ["exact"],
            "global_id": ["exact"],
            "first_name_bn": ["exact"],
            "last_name_bn": ["exact"],
            "other_name": ["exact"],
            "first_name_en": ["exact"],
            "last_name_en": ["exact"],
            "father_name_bn": ["exact"],
            "father_name_en": ["exact"],
            "mother_name_bn": ["exact"],
            "mother_name_en": ["exact"],
            "spouse_name_bn": ["exact"],
            "spouse_name_en": ["exact"],
            "citizenship": ["exact"],
            "privacy_law": ["exact"],
            "marital_status": ["exact"],
            "gender": ["exact"],
            "photo_path": ["exact"],
            "photo_date": ["exact"],
            "position": ["exact"],
            "monthly_earning": ["exact"],
            "reference_salary": ["exact"],
            "present_address": ["exact"],
            "permanent_address": ["exact"],
            "phone_number": ["exact"],
            "email": ["exact"],
            "related_user_id": ["exact"],
            "birth_date": ["exact"],
            "nid": ["exact"],
            "birth_certificate_no": ["exact"],
            "passport_no": ["exact"],
            "registration_date": ["exact"],
            "life_status": ["exact", "icontains"],
            "disability_status": ["exact", "icontains"],
            "death_date": ["icontains"],
            "status": ["exact"],
            **prefix_filterset("related_user__", InteractiveUserGQLType._meta.filter_fields),
            **prefix_filterset("present_location__", LocationGQLType._meta.filter_fields),
            **prefix_filterset("permanent_location__", LocationGQLType._meta.filter_fields),
        }
        connection_class = ExtendedConnection

        def resolve_join_dates(self, info):
            return WorkforceEmployeeDesignation.objects.filter(
                workforce_employee_id=self.id,
                status__iexact='active'
            ).order_by('-id').first()

        def resolve_resignation_dates(self, info):
            return WorkforceEmployeeDesignation.objects.filter(
                workforce_employee_id=self.id,
                status__iexact='active'
            ).order_by('-id').first()

        def resolve_resignation_reasons(self, info):
            return WorkforceEmployeeDesignation.objects.filter(
                workforce_employee_id=self.id,
                status__iexact='active'
            ).order_by('-id').first()

        def resolve_monthly_salary(self, info):
            return WorkforceEmployeeDesignation.objects.filter(
                workforce_employee_id=self.id,
                status__iexact='active'
            ).order_by('-id').first()

        def resolve_positions(self, info):
            return WorkforceEmployeeDesignation.objects.filter(
                workforce_employee_id=self.id,
                status__iexact='active'
            ).order_by('-id').first()

        def resolve_workforce_company_ids(self, info):
            return WorkforceEmployeeDesignation.objects.filter(
                workforce_employee_id=self.id,
                status__iexact='active'
            ).order_by('-id').first()

        def resolve_workforce_office_ids(self, info):
            return WorkforceEmployeeDesignation.objects.filter(
                workforce_employee_id=self.id,
                status__iexact='active'
            ).order_by('-id').first()

        def resolve_workforce_factory_ids(self, info):
            return WorkforceEmployeeDesignation.objects.filter(
                workforce_employee_id=self.id,
                status__iexact='active'
            ).order_by('-id').first()


class WorkforceApplicationSummaryGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceApplicationSummary
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "application_data": [],
            "meeting_date": ["exact"],
            "remarks": [],
            "name": ["exact"],
            "status": ["exact"],
            "organization_type": ["exact"],
            "section_type": ["exact"],
            "year": ["exact"],
            "month": ["exact"],
            "user_ids": [],
        }
        connection_class = ExtendedConnection


class WorkforceApplicationGQLType(DjangoObjectType):
    workforce_employee = graphene.Field(lambda: WorkforceEmployeeGQLType)
    workforce_application_movement = graphene.Field(lambda: WorkforceApplicationMovementGQLType)
    workforce_application_movements = graphene.List(lambda: WorkforceApplicationMovementGQLType)
    application_receive_date = graphene.DateTime()
    application_forward_date = graphene.DateTime()
    last_movement_date = graphene.DateTime()

    class Meta:
        model = WorkforceApplication
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "workforce_employee_verification": [],
            "workforce_employee_verification_remarks": [],
            "employee_designation_info": [],
            "employee_document_info": [],
            "employee_bank_info": [],
            "employee_bank_info_verification": [],
            "employee_bank_info_verification_remarks": [],
            "employee_dependent_info": [],
            "employee_dependent_info_verification": [],
            "employee_dependent_info_verification_remarks": [],
            "employee_accident_info": [],
            "employee_accident_info_verification": [],
            "employee_accident_info_verification_remarks": [],
            "employee_children_info": [],
            "employee_children_info_verification": [],
            "employee_children_info_verification_remarks": [],
            "applicant_info": [],
            "applicant_info_verification": [],
            "applicant_info_verification_remarks": [],
            "institution_info": [],
            "institution_info_verification": [],
            "institution_info_verification_remarks": [],
            "doctors_entry": [],
            "doctors_entry_verification": [],
            "doctors_entry_verification_remarks": [],
            "organization_id": ["exact"],
            "organization_type": ["exact"],
            "employee_employer_id": ["exact"],
            "employee_factory_id": ["exact"],
            "application_type": ["exact"],
            "association_type": ["exact"],
            "is_submitted": ["exact"],
            "phone_number": ["exact"],
            "tracking_number": ["exact"],
            **prefix_filterset("workforce_employee__", WorkforceEmployeeGQLType._meta.filter_fields),
            # **prefix_filterset("application__",lambda :WorkforceApplicationMovementGQLType._meta.filter_fields),
            **prefix_filterset("cf_application_summary__", WorkforceApplicationSummaryGQLType._meta.filter_fields),
            **prefix_filterset("eis_application_summary__", WorkforceApplicationSummaryGQLType._meta.filter_fields),
            **prefix_filterset("blwf_application_summary__", WorkforceApplicationSummaryGQLType._meta.filter_fields),
            "grant_money_id": ["exact"],
            "metadata": [],
            "metadata_verification": [],
            "metadata_verification_remarks": [],
            "grant_amount": ["exact"],
            "submitted_by": ["exact"],
            "application_for": ["exact"],
            "status": ["exact"],
            # enable filtering by fields on WorkforceApplicationMovement via reverse FK
            "application__application_to_id": ["exact"],
            "application__application_from_id": ["exact"],
            "last_base_salary": ["exact"],
            "doctors_diagnosis": ["exact"],
            "doctors_recommended_donation": ["exact"],
            "doctors_flag": ["exact"],
            "doctors_flag_note": ["exact"],
            "eis_payment_type": ["exact"],
            "eis_calculated_amount": ["exact"],
            "eis_approved_amount": ["exact"],
            "eis_initial_monthly_amount": ["exact"],
            "eis_monthly_amount": ["exact"],
            "pv_factor": ["exact"],
            "initial_replacement_rate": ["exact"],
            "deceased_worker_info": [],
            "deceased_worker_info_verification": [],
            "deceased_worker_info_verification_remarks": [],
            "committee_id": ["exact"],
            "workforce_employee__nid": ["exact"],
            "application__status": ["exact"],
            "committee_remarks": ["exact"],
        }
        connection_class = ExtendedConnection

    def resolve_workforce_employee(self, info):
        return self.workforce_employee

    def resolve_workforce_application_movement(self, info, **kwargs):
        return WorkforceApplicationMovement.objects.filter(
            application_id=self.id, is_current=True
        ).first()

    def resolve_workforce_application_movements(self, info, **kwargs):
        return WorkforceApplicationMovement.objects.filter(
            application_id=self.id
        ).order_by("-id")

    def resolve_last_movement_date(self, info):
        return getattr(self, "lastMovementDate", None)

    def resolve_application_receive_date(self, info):
        return getattr(self, "applicationReceiveDate", None)

    def resolve_application_forward_date(self, info):
        return getattr(self, "applicationForwardDate", None)


class WorkforceEmployeeDesignationGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceEmployeeDesignation
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "workforce_application_id": ['exact'],
            "id": ["exact"],
            "workforce_employee_id": ["exact"],
            "workforce_company_id": ["exact"],
            "workforce_factory_id": ["exact"],
            "workforce_office_id": ["exact"],
            "position": ["exact"],
            "join_date": ["exact"],
            "resignation_date": ["exact"],
            "resignation_reason": ["exact", "icontains"],
            "monthly_salary": ["exact"],
            "status": ["exact", "icontains"],
            **prefix_filterset("workforce_employee__", {
                "email": ["exact"],
                "nid": ["exact", "icontains"],
            }),
        }
        connection_class = ExtendedConnection


class WorkforceBankGQLType(DjangoObjectType):
    class Meta:
        model = Bank
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "name_en": ["exact", "icontains"],
            "name_bn": ["exact", "icontains"],
            "bank_code": ["exact", "icontains"],
            "branch_code": ["exact", "icontains"],
            "district_code": ["exact", "icontains"],
            "district_name_en": ["exact", "icontains"],
            "district_name_bn": ["exact", "icontains"],
            "routing_number": ["exact"],
            "parent": ["exact"],
            "contact_number": ["exact"],
            "type": ["exact"],
            "status": ["exact", "icontains"],
        }
        connection_class = ExtendedConnection


class WorkforceEmployeeDependentGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceEmployeeDependent
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            **prefix_filterset("workforce_application__", WorkforceApplicationGQLType._meta.filter_fields),
            "eis_insurance_no": ["exact"],
            "name_en": ["exact", "icontains"],
            "name_bn": ["exact", "icontains"],
            "father_name_bn": ["exact", "icontains"],
            "father_name_en": ["exact", "icontains"],
            "mother_name_bn": ["exact", "icontains"],
            "mother_name_en": ["exact", "icontains"],
            "marital_status": ["exact"],
            "gender": ["exact"],
            "occupation": ["exact", "icontains"],
            "email": ["exact"],
            "phone_number": ["exact"],
            "birth_date": ["exact"],
            "nid": ["exact"],
            "birth_certificate_no": ["exact"],
            **prefix_filterset("bank__", WorkforceBankGQLType._meta.filter_fields),
            "bank_account_no": ["exact"],
            "bank_account_holder_name": ["exact", "icontains"],
            "eis_payment_type": ["exact"],
            "eis_calculated_amount": ["exact"],
            "eis_approved_amount": ["exact"],
            "eis_monthly_amount": ["exact"],
            "eis_initial_monthly_amount": ["exact"],
            "pv_factor": ["exact"],
            "initial_replacement_rate": ["exact"],
            "parent_dependent": ["exact"],
            "present_address": [],
            "permanent_address": [],
            "life_status": ["exact", "icontains"],
            "death_date": ["exact"],
            "disability_status": ["exact", "icontains"],
            "disability_type": ["exact", "icontains"],
            "relation_with_worker": ["exact", "icontains"],
            "last_verification_date": ["exact"],
            "status": ["exact", "icontains"],
            "percentage_of_cf_grant": ["exact"],
            "is_eligible": ["exact", "icontains"],
            "banking_info_id": ["exact"],
            "account_holder_type": ["exact"],
            "attachments": [],
            "account_holder_relation_with_dependent": ["exact"],
            "account_holder_dob": ["exact"],
            "account_holder_nid": ["exact"],
            "remarks": ["exact", "icontains"],
            **prefix_filterset("present_location__", LocationGQLType._meta.filter_fields),
            **prefix_filterset("permanent_location__", LocationGQLType._meta.filter_fields),
        }
        connection_class = ExtendedConnection


class WorkforceEmployeeAccidentGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceEmployeeAccident
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "workforce_application_id": ['exact'],
            "employee_id": ["exact"],
            "injury_type": ["exact", "contains"],
            "accident_date": ["exact"],
            "accident_time": ["exact"],
            "accident_type": ["exact", "contains"],
            "duty_status": ["exact", "contains"],
            "in_outside_factory": ["exact", "contains"],
            "death_date": ["exact"],
            "description": ["exact", "contains"],
            "accident_location": ["exact"],
            "rejoin_date": ["exact"],
            "status": ["exact", "icontains"],
        }
        connection_class = ExtendedConnection


class WorkforceEmployeeAccountInfoGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceEmployeeAccountInfo
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "beneficiary_type": ["exact"],
            "beneficiary_id": ["exact"],
            "on_behalf_of": ["exact", "contains"],
            "present_location_id": ["exact"],
            "permanent_location_id": ["exact"],
            "bank_id": ["exact"],
            "branch_id": ["exact"],
            "account_holder_name": ["exact", "contains"],
            "account_owner_name": ["exact", "contains"],
            "account_number": ["exact", "contains"],
            "status": ["exact", "icontains"],
            **prefix_filterset("present_location__", LocationGQLType._meta.filter_fields),
            **prefix_filterset("permanent_location__", LocationGQLType._meta.filter_fields),
        }
        connection_class = ExtendedConnection


class WorkforceDocumentGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceDocument
        interfaces = (graphene.relay.Node,)
        connection_class = ExtendedConnection
        filter_fields = {
            "id": ["exact"],
            "workforce_application_id": ["exact"],
            "holder_id": ["exact"],
            "holder_type": ["exact", "icontains"],
            "verifier_id": ["exact"],
            "approver_id": ["exact"],
            "factory_id": ["exact"],
            "application_summary_id": ["exact"],
            "workforce_employee_banking_info": ["exact"],
            "workforce_document_type_id": ["exact"],
            "workforce_dependent_id": ["exact"],
            "note": ["exact", "icontains"],
            "document_type": ["exact", "icontains"],
            "path": ["exact"],
            "url": ["exact"],
            "submission_date": ["exact"],
            "verification_date": ["exact"],
            "approval_date": ["exact"],
            "remarks": ["exact", "icontains"],
            "status": ["exact", "icontains"],
            "is_verify_request": ["exact"],
            "verify_request_reason": ["exact"],
            **prefix_filterset("workforce_application__", WorkforceApplicationGQLType._meta.filter_fields),
        }


class WorkforceTempDocumentGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceTempDocument
        interfaces = (graphene.relay.Node,)
        connection_class = ExtendedConnection
        filter_fields = {
            "id": ["exact"],
            "workforce_application_id": ["exact"],
            "workforce_document_type_id": ["exact"],
            "form_step_no": ["exact"],
            "field_key": ["exact"],
            "document_type": ["exact", "icontains"],
            "upload_category": ["exact"],
            "item_index": ["exact"],
        }


class WorkforceDocumentTypeGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceDocumentType
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "field_id": ["exact"],
            "document_type": ["exact"],
            "application_type": ["exact"],
            "organization_type": ["exact"],
            "application_for": ["exact", "icontains"],
            "document_type_no": ["exact"],
            "document_count": ["exact"],
            "name_bn": ["exact", "contains"],
            "name_en": ["exact", "contains"],
            "workforce_disease": ["exact"],
            "mandatory_for_applicant": ["exact"],
            "form_step_no": ["exact"],
            "status": ["exact"],
        }
        connection_class = ExtendedConnection


class WorkforceDocumentMapGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceDocumentMap
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "workforce_application_id": ["exact"],
            "workforce_document_id": ["exact"],
            "verified_by_id": ["exact"],
            "verified_by_role_id": ["exact"],
            "verification_date": ["icontains"],
            "note": ["icontains"],
            "status": ["exact"],
        }
        connection_class = ExtendedConnection


class WorkforceUserGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceUser
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "name_bn": ["exact", "contains"],
            "first_name_en": ["exact", "contains"],
            "last_name_en": ["exact", "contains"],
            "nid": ["exact", "contains"],
            "birth_certificate_no": ["exact"],
            "phone_number": ["exact"],
            "status": ["exact"],
        }
        connection_class = ExtendedConnection


class WorkforceOtpGQLType(graphene.ObjectType):
    status = graphene.String()
    name_bn = graphene.String()
    first_name_en = graphene.String()
    nid = graphene.String()
    birth_certificate_no = graphene.String()
    phone_number = graphene.String()


class WorkforceApplicationMovementFilter(django_filters.FilterSet):
    application_to_id = django_filters.CharFilter(method="filter_application_to_id")
    application_from_id = django_filters.CharFilter(method="filter_application_from_id")
    application_id = django_filters.CharFilter(method="filter_application_id")

    def filter_application_to_id(self, queryset, name, value):
        if not value:
            return queryset
        v = value.strip()
        if v.isdigit():
            return queryset.filter(**{name: int(v)})
        try:
            _, dbid = from_global_id(v)
            return queryset.filter(**{name: int(dbid)})
        except Exception:
            return queryset.none()

    def filter_application_from_id(self, queryset, name, value):
        if not value:
            return queryset
        v = value.strip()
        if v.isdigit():
            return queryset.filter(**{name: int(v)})
        try:
            _, dbid = from_global_id(v)
            return queryset.filter(**{name: int(dbid)})
        except Exception:
            return queryset.none()

    def filter_application_id(self, queryset, name, value):
        try:
            _, real_id = from_global_id(value)
            application_id = real_id
        except Exception:
            application_id = value

        return queryset.filter(application_id=application_id)

    class Meta:
        model = WorkforceApplicationMovement
        fields = {
            "id": ["exact"],
            "application_id": ["exact"],
            "note": ["exact", "contains"],
            "action": ["exact", "contains"],
            "to_employee_record_id": ["exact"],
            "from_employee_record_id": ["exact"],
            "application_from_id": ["exact"],
            "application_to_id": ["exact"],
            "deadline_date": ["exact"],
            "is_reverted": ["exact"],
            "reverting_date": ["exact"],
            "reverted_by_id": ["exact"],
            "from_office_designation_id": ["exact"],
            "to_office_designation_id": ["exact"],
            "from_role_id": ["exact"],
            "to_role_id": ["exact"],
            "revert_note": ["exact"],
            "status": ["exact", "icontains"],
        }


class WorkforceApplicationMovementGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceApplicationMovement
        interfaces = (graphene.relay.Node,)
        filterset_class = WorkforceApplicationMovementFilter
        connection_class = ExtendedConnection


class WorkforceApplicationSummaryMovementGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceApplicationSummaryMovement
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "application_summary_id": [],
            "comment": [],
            "action": ["exact"],
            "from_workforce_organization_employee_id": ["exact"],
            "to_workforce_organization_employee_id": ["exact"],
            "is_current": ["exact"],
            "is_cc": ["exact"],
            "is_committee_head": ["exact"],
            "is_committee_member": ["exact"],
            "deadline_date": ["exact"],
            "is_reverted": ["exact"],
            "reverting_date": ["exact"],
            "reverted_by_id": ["exact"],
            "revert_note": [],
            "status": ["exact"]
        }
        connection_class = ExtendedConnection


class WorkforceGrantMoneyGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceGrantMoney
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "organization_type": ["exact"],
            "application_type": ["exact"],
            "application_type_name_bn": ["exact"],
            "application_type_name_en": ["exact"],
            "grant_money": ["exact"],
            "application_type_no": ["exact"],
            "status": ["exact"],
        }
        connection_class = ExtendedConnection


class WorkforceDiseasesGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceDiseases
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "grade": ["exact"],
            "disease_type": ["exact"],
            "disease_name": ["exact"],
            "disease_no": ["exact"],
            "documents": [],
            "minimum_donation_amount": ["exact"],
            "maximum_donation_amount": ["exact"],
            "status": ["exact"],
        }
        connection_class = ExtendedConnection


class WorkforceEducationGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceEducation
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            **prefix_filterset("application__", WorkforceApplicationGQLType._meta.filter_fields),
            "workforce_employee": ["exact"],
            "workforce_dependant": ["exact"],
            "education_level": ["exact", "icontains"],
            "applicant_type": ["exact", "icontains"],
            "education_board": ["exact", "icontains"],
            "passing_year": ["exact"],
            "roll_number": ["exact", "icontains"],
            "registration_number": ["exact", "icontains"],
            "result": ["exact", "gte", "lte"],
            "institution": ["exact", "icontains"],
            "child_name_en": ["exact", "icontains"],
            "child_name_bn": ["exact", "icontains"],
            "child_birth_date": ["exact", "icontains"],
            "child_nid_no": ["exact", "icontains"],
            "child_birth_certificate_no": ["exact", "icontains"],
            "study_class": ["exact", "icontains"],
        }
        connection_class = ExtendedConnection


class WorkforceEmployeeBankingInfoGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceEmployeeBankingInfo
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            "account_holder_name": ["exact", "icontains"],
            "employee_id": ["exact"],
            "application_id": ["exact"],
            "dependant_id": ["exact"],
            "branch_id": ["exact"],
            "type": ["exact", "icontains"],
            "amount": ["exact", "icontains"],
            "account_no": ["exact", "icontains"],
            "bank_account_type": ["exact", "icontains"],
            "nid": ["exact", "icontains"],
            "date_of_birth": ["exact", "icontains"],
            "relation_with_dependent": ["exact", "icontains"],
            "status": ["exact"],
            "account_holder_type": ["exact"],
            "parent_dependent_id": ["exact"]
        }
        connection_class = ExtendedConnection


class WorkforceFactoryRegistrationGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceFactoryRegistration
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "factory_id": ['exact'],
            "name_bn": ['exact'],
            "name_en": ['exact'],
            "location": ['exact'],
            "address": ['exact'],
            "phone_number": ['exact'],
            "email": ['exact'],
            "website": ['exact'],
            "status": ['exact'],
            "association_type": ['exact'],
            "representative_type": ['exact'],
            "representative_name_bn": ['exact'],
            "representative_name_en": ['exact'],
            "representative_location": ['exact'],
            "representative_address": ['exact'],
            "representative_phone_number": ['exact'],
            "representative_email": ['exact'],
            "representative_nid": ['exact'],
            "representative_passport_no": ['exact'],
            "representative_birth_date": ['exact'],
            "representative_position": ['exact'],
            "approval_status": ['exact']
        }
        connection_class = ExtendedConnection


class WorkforcePostofficeGQLType(graphene.ObjectType):
    id = graphene.String()
    w_code = graphene.String(required=True)
    post_code = graphene.String()
    post_office = graphene.String()
    name_en = graphene.String()
    name_bn = graphene.String()
    status = graphene.String()


class WorkforceUserRoleGQLType(graphene.ObjectType):
    id = graphene.String()
    role_id = graphene.String()
    user_id = graphene.String()
    last_name = graphene.String()
    other_names = graphene.String()


class WorkforceApplicationMatrixGQLType(graphene.ObjectType):
    application_count = graphene.String()
    application_type = graphene.String()
    approved_count = graphene.String()
    rejected_count = graphene.String()


class WorkforceGenderwiseMatrixGQLType(graphene.ObjectType):
    total_applicant = graphene.String()
    total_dependent = graphene.String()
    male_applicant = graphene.String()
    female_applicant = graphene.String()
    male_dependent = graphene.String()
    total_benefit_amount = graphene.String()
    female_dependent = graphene.String()


class WorkforceMonthwiseApplicationsGQLType(graphene.ObjectType):
    month = graphene.String()
    medical = graphene.String()
    educational = graphene.String()
    death = graphene.String()
    maternityGrant = graphene.String()
    disabilityAssistance = graphene.String()


class WorkforceEISResultType(graphene.ObjectType):
    ID = graphene.String()
    Relationship = graphene.String()
    pv_factor = graphene.String(name="PV_factor")
    pv_total_pension = graphene.String(name="PV_Total_pension")
    pv_topup_pension = graphene.String(name="PV_TopUp_pension")
    initial_replacement_rate = graphene.String(name="Initial_replacement_rate")
    total_initial_monthly_pension = graphene.String(name="Total_initial_monthly_pension")
    topup_monthly_pension = graphene.String(name="Topup_monthly_pension")


class WorkforceEISTotalType(graphene.ObjectType):
    pv_total_pension = graphene.String(name="PV_Total_pension")
    pv_topup_pension = graphene.String(name="PV_TopUp_pension")
    initial_replacement_rate = graphene.String(name="Initial_replacement_rate")
    total_initial_monthly_pension = graphene.String(name="Total_initial_monthly_pension")
    topup_monthly_pension = graphene.String(name="Topup_monthly_pension")


class WorkforceEISDataType(graphene.ObjectType):
    results = graphene.List(WorkforceEISResultType)
    total = graphene.Field(WorkforceEISTotalType)


class WorkforceEISCalculationGQLType(graphene.ObjectType):
    status = graphene.String()
    filename = graphene.String()
    data = graphene.Field(WorkforceEISDataType)


class DayWiseCountGQLType(graphene.ObjectType):
    day1 = graphene.Int()
    day3 = graphene.Int()
    day7 = graphene.Int()
    day10 = graphene.Int()
    day15 = graphene.Int()
    moreThan15 = graphene.Int()


class RoleWiseCountGQLType(graphene.ObjectType):
    roleName = graphene.String()
    userId = graphene.Int()
    lastName = graphene.String()
    otherNames = graphene.String()
    applicationCount = graphene.Int()


class WorkforceApplicationTimewiseMatrixGQLType(graphene.ObjectType):
    total_application_count = graphene.Int()
    day_wise_count = graphene.Field(DayWiseCountGQLType)
    role_wise_count = graphene.List(RoleWiseCountGQLType)


class WorkforceInteractiveUserGQLType(graphene.ObjectType):
    id = graphene.String()
    last_name = graphene.String()
    other_names = graphene.String()
    phone = graphene.String()
    email_id = graphene.String()
    login_name= graphene.String()


class WorkforceEisPaymentProcessGQLType(DjangoObjectType):
    workforce_employee_dependent = graphene.List(WorkforceEmployeeDependentGQLType)
    last_payment_month = graphene.String()

    class Meta:
        model = WorkforceEisPaymentProcess
        interfaces = (graphene.relay.Node,)
        connection_class = ExtendedConnection
        filter_fields = {
            "id": ["exact"],
            "workforce_application_id": ["exact"],
            "bank_account_no": ["exact"],
            "bank_account_holder_name": ["exact"],
            "eis_payment_type": ["exact"],
            "eis_calculated_amount": ["exact"],
            "eis_approved_amount": ["exact"],
            "eis_monthly_amount": ["exact"],
            "month_index": ["exact"],
            "year": ["exact"],
            "processing_date": ["exact"],
            "is_disbursed": ["exact"],
            "approved": ["exact"],
            "noa_confirmed": ["exact"],
            "noa_sms_sent": ["exact"]
        }

    def resolve_workforce_employee_dependent(self, info):
        if self.workforce_employee_dependent:
            return [self.workforce_employee_dependent]
        return []


class WorkforceEisPaymentDisbursementStageGQLType(DjangoObjectType):
    workforce_employee_dependent = graphene.List(WorkforceEmployeeDependentGQLType)
    class Meta:
        model = WorkforceEisPaymentDisbursementStage
        interfaces = (graphene.relay.Node,)
        connection_class = ExtendedConnection
        filter_fields = {
            "id": ["exact"],
            "workforce_application_id": ["exact"],
            "bank_account_no": ["exact"],
            "bank_account_holder_name": ["exact"],
            "eis_payment_type": ["exact"],
            "eis_calculated_amount": ["exact"],
            "eis_approved_amount": ["exact"],
            "eis_monthly_amount": ["exact"],
            "paid_amount" : ["exact"],
            "month_index": ["exact"],
            "year": ["exact"],
            "processing_date": ["exact"],
            "is_disbursed": ["exact"],
            "approved": ["exact"],
            "beneficiary_id": ["exact"],
            "user_confirmed": ["exact"],
        }

    def resolve_workforce_employee_dependent(self, info):
        if self.workforce_employee_dependent:
            return [self.workforce_employee_dependent]
        return []


class WorkforceEisPaymentDisbursementGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceEisPaymentDisbursement
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            # **prefix_filterset("workforce_application__", WorkforceApplicationGQLType._meta.filter_fields),
            # **prefix_filterset("workforce_application_summary__", WorkforceApplicationSummaryGQLType._meta.filter_fields),
            # **prefix_filterset("workforce_employee_dependent__", WorkforceEmployeeDependentGQLType._meta.filter_fields),
            # **prefix_filterset("workforce_bank__", WorkforceBankGQLType._meta.filter_fields),
            "workforce_application_id": ["exact"],
            "bank_account_no": ["exact"],
            "bank_account_holder_name": ["exact"],
            "eis_payment_type": ["exact"],
            "eis_calculated_amount": ["exact"],
            "eis_approved_amount": ["exact"],
            "eis_monthly_amount": ["exact"],
            "month_index": ["exact"],
            "year": ["exact"],
            "disbursement_date": ["exact"],
            # **prefix_filterset("disbursed_by__", InteractiveUserGQLType._meta.filter_fields),
            "disbursed_by": ["exact"],

        }
        connection_class = ExtendedConnection


class WorkforceAllAssociationGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceAllAssociation
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "name_bn": ["exact", "icontains"],
            "name_en": ["exact", "icontains"],
            "address": ["exact", "icontains"],
            "email": ["exact", "icontains"],
            "phone": ["exact", "icontains"],
            "short_name_bn": ["exact", "icontains"],
            "short_name_en": ["exact", "icontains"],
            "web_address": ["exact", "icontains"],
            "status": ["exact", "icontains"],
            "minimum_salary": ["exact", "icontains"],
            "start_date": ["exact", "icontains"]
        }
        connection_class = ExtendedConnection


class WorkforceOtherCompensationInfoGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceOtherCompensationInfo
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            # "workforce_application_id": ["exact"],
            "received_from_organization": ["exact", "icontains"],
            "entry_by": ["exact", "icontains"],
            "date_of_compensation": ["exact", "icontains"],
            "amount": ["exact", "icontains"],
            "status_of_payment": ["exact", "icontains"],
            "is_eis_benefit_adjustment_eligible": ["exact"],
            "remarks": ["exact", "icontains"],
            "payment_type": ["exact", "icontains"],
        }
        connection_class = ExtendedConnection



class WorkforceAssociationUserMapGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceAssociationUserMap
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "all_association": ["exact"],
            "user": ["exact"],
        }
        connection_class = ExtendedConnection



class WorkforceEisBankAdviceGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceEisBankAdvice
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "is_confirmed": ["exact", "icontains"],
            "advice_date": ["exact", "icontains"],
            "remarks": ["exact", "icontains"],
            "month": ["exact", "icontains"],
            "year": ["exact", "icontains"],
        }
        connection_class = ExtendedConnection


class WorkforceCommitteeGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceCommittee
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "name_en": ["exact", "icontains"],
            "name_bn": ["exact", "icontains"],
            "assigned_role": ["exact"],
            "approval_type": ["exact"],
            "organization_type": ["exact"],
        }
        connection_class = ExtendedConnection


class WorkforceCommitteeAssociationMapGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceCommitteeAssociationMap
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "committee": ["exact"],
            "all_association": ["exact"],
        }
        connection_class = ExtendedConnection


class WorkforceCommitteeUserGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceCommitteeUser
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "login_name": ["exact", "icontains"],
            "representative_name": ["exact", "icontains"],
            "representative_name_bn": ["exact", "icontains"],
            "organization_name": ["exact", "icontains"],
            "designation": ["exact", "icontains"],
            "representative_type": ["exact", "icontains"],
            "phone_number": ["exact", "icontains"],
            "email": ["exact", "icontains"],
            "office_address": ["exact", "icontains"],
            "current_address": ["exact", "icontains"],
            "related_user_id": ["exact"],
        }
        connection_class = ExtendedConnection


class WorkforceCommitteeUserMapGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceCommitteeUserMap
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "committee": ["exact"],
            "user": ["exact"],
            "is_noa_signature_user":["exact"],
            "role_in_committee": ["exact"],
            "is_Representative": ["exact"],
        }
        connection_class = ExtendedConnection

class WorkforceCommitteeBankAdviceMapGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceCommitteeBankAdviceMap
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "committee": ["exact"],
            "advice_template":["icontains"]
        }
        connection_class = ExtendedConnection


class WorkforceNotificationGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceNotification
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "notification": ["exact", "icontains"],
            "notification_bn": ["exact", "icontains"],
            "status": ["exact", "icontains"],
            "is_read": ["exact"],
            "user_id": ["exact"],
            "workforce_application_id": ["exact"],
        }
        connection_class = ExtendedConnection

class WebsiteLegalGuidelineGQLType(DjangoObjectType):
    class Meta:
        model = WebsiteLegalGuideline
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "description": ["exact", "icontains"],
            "document_url": ["exact", "icontains"],
            "document_path": ["exact", "icontains"],
        }
        connection_class = ExtendedConnection

class WebsiteVisitorMessageGQLType(DjangoObjectType):
    class Meta:
        model = WebsiteVisitorMessage
        interfaces = (graphene.relay.Node,)
        filter_fields = {
            "id": ["exact"],
            "visitor_name": ["exact", "icontains"],
            "visitor_email": ["exact", "icontains"],
            "visitor_message": ["exact", "icontains"],
        }
        connection_class = ExtendedConnection

class WorkforceLiveCheckRequestGQLType(DjangoObjectType):
    class Meta:
        model = WorkforceLiveCheckRequest
        interfaces = (graphene.relay.Node,)
        connection_class = ExtendedConnection
        filter_fields = {
            "id": ["exact"],
            "workforce_application_id": ["exact"],
            "workforce_application_summary_id": ["exact"],
            "workforce_employee_dependent_id": ["exact"],
            "workforce_document_id": ["exact"],
            "processed_by_id": ["exact"],
            "is_approved": ["exact"],
            "processing_date": ["exact", "gte", "lte"],
            "approval_date": ["exact", "gte", "lte"],
            "beneficiary_id": ["exact", "icontains"],
            "status": ["exact", "icontains"],
            "beneficiary_name_en": ["exact", "icontains"],
            "beneficiary_name_bn": ["exact", "icontains"],
            "reason": ["exact", "icontains"],
            "phone_number": ["exact", "icontains"],
            "is_deleted": ["exact"],
            "date_created": ["exact", "gte", "lte"],
            "date_updated": ["exact", "gte", "lte"],
            "path": ["exact"],
            "url": ["exact"],
        }
