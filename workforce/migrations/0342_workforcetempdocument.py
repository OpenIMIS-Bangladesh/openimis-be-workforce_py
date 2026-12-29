# Created for WorkforceTempDocument model (draft document prefill)

import uuid
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0035_migrate_admin_users_to_superuser'),
        ('workforce', '0341_historicalworkforceeispaymentdisbursementstage_temp_decrement_month_handled_and_more'),
    ]

    operations = [
        migrations.CreateModel(
            name='WorkforceTempDocument',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('form_step_no', models.CharField(blank=True, max_length=100, null=True)),
                ('field_key', models.CharField(max_length=255)),
                ('document_type', models.CharField(max_length=512)),
                ('upload_category', models.CharField(default='applicant', max_length=50)),
                ('item_index', models.IntegerField(blank=True, null=True)),
                ('file_name', models.CharField(max_length=512)),
                ('path', models.CharField(max_length=512)),
                ('url', models.CharField(max_length=512)),
                ('date_created', models.DateTimeField(auto_now_add=True)),
                ('date_updated', models.DateTimeField(auto_now=True)),
                ('holder', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.DO_NOTHING, related_name='temp_document_owner', to='core.interactiveuser')),
                ('workforce_application', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, related_name='temp_documents', to='workforce.workforceapplication')),
                ('workforce_document_type', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.DO_NOTHING, related_name='temp_document_types', to='workforce.workforcedocumenttype')),
            ],
            options={
                'db_table': 'workforce_temp_documents',
                'managed': True,
                'indexes': [
                    models.Index(fields=['workforce_application', 'form_step_no'], name='workforce_t_workfor_0a7f6d_idx'),
                ],
                'constraints': [
                    models.UniqueConstraint(fields=('workforce_application', 'field_key'), name='unique_temp_doc_per_app_field'),
                ],
            },
        ),
    ]
