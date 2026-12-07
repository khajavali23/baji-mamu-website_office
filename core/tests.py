import io
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .forms import NavbarForm
from .models import Navbar


class NavbarSectionImageTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()

        self.user = get_user_model().objects.create_user(
            username='section-editor',
            password='test-password',
        )
        self.client.force_login(self.user)
        self.navbar = Navbar.objects.create(
            name='Human Resources',
            url='/hr/',
            order=1,
        )

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def make_image(self, name='section.png', color='red'):
        image_bytes = io.BytesIO()
        Image.new('RGB', (12, 8), color=color).save(image_bytes, format='PNG')
        return SimpleUploadedFile(
            name,
            image_bytes.getvalue(),
            content_type='image/png',
        )

    def navbar_form_data(self):
        return {
            'name': self.navbar.name,
            'url': self.navbar.url,
            'order': self.navbar.order,
            'is_active': 'on',
        }

    def test_dashboard_upload_replace_remove_and_frontend_display(self):
        edit_url = reverse('navbar_edit', args=[self.navbar.pk])

        response = self.client.get(edit_url)
        self.assertContains(response, 'No section image uploaded.')

        response = self.client.post(
            edit_url,
            {**self.navbar_form_data(), 'image': self.make_image()},
        )
        self.assertRedirects(response, reverse('navbars'))

        self.navbar.refresh_from_db()
        first_image_name = self.navbar.image.name
        self.assertTrue(
            (Path(self.media_dir.name) / first_image_name).is_file()
        )
        response = self.client.get(reverse('navbar_detail', args=[self.navbar.pk]))
        self.assertContains(response, f'src="{self.navbar.image.url}"')

        response = self.client.get(edit_url)
        self.assertContains(response, 'Current section image')
        response = self.client.post(
            edit_url,
            {**self.navbar_form_data(), 'image': self.make_image(color='blue')},
        )
        self.assertRedirects(response, reverse('navbars'))

        self.navbar.refresh_from_db()
        self.assertNotEqual(self.navbar.image.name, first_image_name)
        response = self.client.get(reverse('navbar_detail', args=[self.navbar.pk]))
        self.assertContains(response, f'src="{self.navbar.image.url}"')

        response = self.client.post(
            edit_url,
            {**self.navbar_form_data(), 'image-clear': 'on'},
        )
        self.assertRedirects(response, reverse('navbars'))
        self.navbar.refresh_from_db()
        self.assertFalse(self.navbar.image)
        response = self.client.get(reverse('navbar_detail', args=[self.navbar.pk]))
        self.assertNotContains(response, 'consolidated-section-image')

    def test_image_field_rejects_non_image_upload(self):
        form = NavbarForm(
            data=self.navbar_form_data(),
            files={
                'image': SimpleUploadedFile(
                    'not-an-image.txt',
                    b'not an image',
                    content_type='text/plain',
                )
            },
            instance=self.navbar,
        )

        self.assertFalse(form.is_valid())
        self.assertIn('image', form.errors)
