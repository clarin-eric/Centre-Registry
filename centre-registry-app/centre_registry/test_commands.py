from datetime import timedelta

from centre_registry.models import AssessmentDates
from centre_registry.models import Centre
from centre_registry.models import CertificationStatus
from centre_registry.models import TypeCertificationStatus
from django.core import mail
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone


class UpdateCertificationStatusTestCase(TestCase):
    fixtures = ["test_data"]

    def test_certification_without_assessment_date_is_skipped(self):
        today = timezone.now().date()
        expired_dates = AssessmentDates.objects.create(
            issuedate=today - timedelta(days=365),
            duedate=today - timedelta(days=1))
        expired = TypeCertificationStatus.objects.create(
            certification_status=CertificationStatus.objects.get(status="Certified"),
            assessmentdate=expired_dates)
        undated = TypeCertificationStatus.objects.create(
            certification_status=CertificationStatus.objects.get(status="Pending"))

        # Centres are ordered by shorthand, so the expired one is handled first.
        first_centre, second_centre = Centre.objects.all()[:2]
        first_centre.type_certification_status_fks.set([expired])
        second_centre.type_certification_status_fks.set([undated])

        call_command("update_certification_status")

        expired.refresh_from_db()
        undated.refresh_from_db()
        self.assertEqual(expired.certification_status.status, "Pending (recertification)")
        self.assertEqual(undated.certification_status.status, "Pending")
        self.assertEqual(len(mail.outbox), 1)
