from datetime import date
import io
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .forms import (
    DirectoryEmployeeForm,
    DepartmentForm,
    NavigationDocumentForm,
    NavigationPageForm,
    NavbarForm,
    PRDocumentCategoryForm,
    PRDocumentForm,
    SubdepartmentForm,
)
from .models import (
    ActivityLog,
    Banner,
    BannerButton,
    Department,
    DirectoryEmployee,
    Navbar,
    NavigationDocument,
    NavigationImage,
    NavigationItem,
    NavigationLink,
    NavigationPage,
    News,
    OrganizationStructure,
    PageDocument,
    PageImage,
    PageLink,
    PRAnnualReportFeature,
    PRDocument,
    PRDocumentCategory,
    Subdepartment,
)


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


class NavbarBackgroundImageTests(TestCase):
    # Same setup and helpers as the section image tests, without re-running those tests.
    setUp = NavbarSectionImageTests.setUp
    tearDown = NavbarSectionImageTests.tearDown
    make_image = NavbarSectionImageTests.make_image
    navbar_form_data = NavbarSectionImageTests.navbar_form_data

    def test_create_navbar_with_and_without_background_image(self):
        add_url = reverse('navbar_add')
        response = self.client.get(add_url)
        self.assertContains(response, 'Background Image (Optional)')
        self.assertContains(response, 'No background image uploaded.')

        response = self.client.post(add_url, {'name': 'Plain', 'url': '', 'order': 5, 'is_active': 'on'})
        self.assertRedirects(response, reverse('navbars'))
        plain = Navbar.objects.get(name='Plain')
        self.assertFalse(plain.background_image)

        response = self.client.post(add_url, {
            'name': 'Pictured', 'url': '', 'order': 6, 'is_active': 'on',
            'background_image': self.make_image('bg.png', 'green'),
        })
        self.assertRedirects(response, reverse('navbars'))
        pictured = Navbar.objects.get(name='Pictured')
        self.assertTrue(pictured.background_image.name.startswith('section-images/'))
        self.assertTrue((Path(self.media_dir.name) / pictured.background_image.name).is_file())

    def test_edit_upload_keep_and_remove_background_image(self):
        edit_url = reverse('navbar_edit', args=[self.navbar.pk])
        response = self.client.post(edit_url, {**self.navbar_form_data(), 'background_image': self.make_image('bg.png')})
        self.assertRedirects(response, reverse('navbars'))
        self.navbar.refresh_from_db()
        stored = self.navbar.background_image.name
        self.assertTrue(stored)

        response = self.client.get(edit_url)
        self.assertContains(response, 'Current background image')
        self.assertContains(response, f'src="{self.navbar.background_image.url}"')

        # Saving other changes without choosing a file keeps the image.
        response = self.client.post(edit_url, {**self.navbar_form_data(), 'order': 9})
        self.assertRedirects(response, reverse('navbars'))
        self.navbar.refresh_from_db()
        self.assertEqual(self.navbar.order, 9)
        self.assertEqual(self.navbar.background_image.name, stored)

        response = self.client.post(edit_url, {**self.navbar_form_data(), 'background_image-clear': 'on'})
        self.assertRedirects(response, reverse('navbars'))
        self.navbar.refresh_from_db()
        self.assertFalse(self.navbar.background_image)

    def test_background_image_rejects_non_image_upload(self):
        form = NavbarForm(
            data=self.navbar_form_data(),
            files={'background_image': SimpleUploadedFile('x.txt', b'not an image', content_type='text/plain')},
            instance=self.navbar,
        )
        self.assertFalse(form.is_valid())
        self.assertIn('background_image', form.errors)


class CorporateDirectoryTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.client.defaults['HTTP_HOST'] = '127.0.0.1'

        self.user = get_user_model().objects.create_user(
            username='directory-editor',
            password='test-password',
        )
        self.navbar = Navbar.objects.create(name='Arab Invest')
        self.item = NavigationItem.objects.create(
            navbar=self.navbar,
            name='Corporate Directory',
            item_type='page',
        )
        self.page = NavigationPage.objects.create(
            navigation_item=self.item,
            heading='Arab Invest',
            content='Corporate Directory\nUse & Extensions',
        )
        self.document = NavigationDocument.objects.create(
            navigation_item=self.item,
            name='Telephone numbers',
            document=SimpleUploadedFile(
                'telephone-numbers.pdf',
                b'%PDF-1.4 test document',
                content_type='application/pdf',
            ),
        )

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def make_image(self, color='green'):
        image_bytes = io.BytesIO()
        Image.new('RGB', (12, 8), color=color).save(
            image_bytes,
            format='PNG',
        )
        return SimpleUploadedFile(
            'directory.png',
            image_bytes.getvalue(),
            content_type='image/png',
        )

    def test_directory_shows_active_records_image_and_existing_pdf(self):
        self.page.image = self.make_image()
        self.page.save()
        active_employee = DirectoryEmployee.objects.create(
            name='Directory Test Employee',
            extension='4210',
        )
        inactive_employee = DirectoryEmployee.objects.create(
            name='Inactive Test Employee',
            extension='4211',
            is_active=False,
        )

        response = self.client.get(
            reverse('page_detail', args=[self.page.pk])
        )

        self.assertTemplateUsed(response, 'frontend/corporate_directory.html')
        self.assertContains(response, f'src="{self.page.image.url}"')
        self.assertContains(response, active_employee.name)
        self.assertContains(response, active_employee.extension)
        self.assertNotContains(response, inactive_employee.name)
        self.assertContains(response, self.document.document.url)
        self.assertContains(response, 'id="directorySearch"')

        response = self.client.get(
            reverse('navbar_detail', args=[self.navbar.pk])
        )
        self.assertContains(
            response,
            reverse('page_detail', args=[self.page.pk]),
        )

        self.client.force_login(self.user)
        response = self.client.get(
            reverse('page_edit', args=[self.page.pk])
        )
        self.assertContains(response, 'Current page image')

        form = NavigationPageForm(instance=self.page)
        self.assertTrue(
            form.fields['navigation_item'].queryset.filter(
                pk=self.item.pk
            ).exists()
        )
        document_form = NavigationDocumentForm(instance=self.document)
        self.assertTrue(
            document_form.fields['navigation_item'].queryset.filter(
                pk=self.item.pk
            ).exists()
        )

    def test_dashboard_can_upload_replace_and_clear_directory_page_image(self):
        self.client.force_login(self.user)
        edit_url = reverse('page_edit', args=[self.page.pk])
        page_data = {
            'navigation_item': str(self.item.pk),
            'heading': self.page.heading,
            'content': self.page.content,
        }

        response = self.client.post(
            edit_url,
            {**page_data, 'image': self.make_image()},
        )
        self.assertRedirects(response, reverse('page_list'))
        self.page.refresh_from_db()
        first_image = self.page.image.name
        self.assertTrue((Path(self.media_dir.name) / first_image).is_file())
        self.assertContains(
            self.client.get(reverse('page_detail', args=[self.page.pk])),
            f'src="{self.page.image.url}"',
        )

        response = self.client.post(
            edit_url,
            {**page_data, 'image': self.make_image(color='blue')},
        )
        self.assertRedirects(response, reverse('page_list'))
        self.page.refresh_from_db()
        self.assertNotEqual(self.page.image.name, first_image)

        response = self.client.post(
            edit_url,
            {**page_data, 'image-clear': 'on'},
        )
        self.assertRedirects(response, reverse('page_list'))
        self.page.refresh_from_db()
        self.assertFalse(self.page.image)

    def test_directory_communication_is_scoped_and_unpublished_content_hidden(self):
        directory_banner = Banner.objects.create(
            title='Directory banner',
            placement='corporate_directory',
        )
        hidden_banner = Banner.objects.create(
            title='Hidden directory banner',
            placement='corporate_directory',
            is_active=False,
        )
        homepage_banner = Banner.objects.create(
            title='Homepage banner',
            placement='homepage',
        )
        directory_news = News.objects.create(
            heading='Directory news',
            paragraph='Directory update',
            date=date(2026, 12, 7),
            placement='corporate_directory',
        )
        hidden_news = News.objects.create(
            heading='Hidden directory news',
            paragraph='Unpublished update',
            date=date(2026, 12, 7),
            placement='corporate_directory',
            is_active=False,
        )
        homepage_news = News.objects.create(
            heading='Homepage news',
            paragraph='Homepage update',
            date=date(2026, 12, 7),
            placement='homepage',
        )

        response = self.client.get(
            reverse('page_detail', args=[self.page.pk])
        )
        self.assertContains(response, directory_banner.title)
        self.assertContains(response, directory_news.heading)
        self.assertNotContains(response, hidden_banner.title)
        self.assertNotContains(response, hidden_news.heading)
        self.assertNotContains(response, homepage_banner.title)
        self.assertNotContains(response, homepage_news.heading)

        response = self.client.get(reverse('home'))
        self.assertContains(response, homepage_banner.title)
        self.assertContains(response, homepage_news.heading)
        self.assertNotContains(response, directory_banner.title)
        self.assertNotContains(response, directory_news.heading)

    def test_dashboard_employee_crud_requires_login_and_validates_extensions(self):
        management_url = reverse('corporate_directory_management')
        response = self.client.get(management_url)
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={management_url}",
        )

        self.client.force_login(self.user)
        management_response = self.client.get(management_url)
        self.assertEqual(management_response.status_code, 200)
        self.assertContains(
            management_response,
            reverse('page_edit', args=[self.page.pk]),
        )
        self.assertContains(
            management_response,
            reverse('directory_employees_list'),
        )
        self.assertContains(
            management_response,
            'placement=corporate_directory',
        )

        banner_response = self.client.get(
            f"{reverse('banner_add')}?placement=corporate_directory"
        )
        self.assertEqual(
            banner_response.context['form'].initial['placement'],
            'corporate_directory',
        )
        news_response = self.client.get(
            f"{reverse('news_add')}?placement=corporate_directory"
        )
        self.assertEqual(
            news_response.context['form'].initial['placement'],
            'corporate_directory',
        )

        add_url = reverse('directory_employees_add')
        response = self.client.post(
            add_url,
            {
                'name': 'Directory Test Employee',
                'extension': '4210',
                'department': 'Operations',
                'order': '1',
                'is_active': 'on',
            },
        )
        self.assertRedirects(response, reverse('directory_employees_list'))
        employee = DirectoryEmployee.objects.get(extension='4210')

        edit_url = reverse('directory_employees_edit', args=[employee.pk])
        response = self.client.post(
            edit_url,
            {
                'name': 'Updated Directory Employee',
                'extension': '4212',
                'department': 'Operations',
                'order': '2',
                'is_active': 'on',
            },
        )
        self.assertRedirects(response, reverse('directory_employees_list'))
        employee.refresh_from_db()
        self.assertEqual(employee.name, 'Updated Directory Employee')
        self.assertEqual(employee.extension, '4212')

        invalid_form = DirectoryEmployeeForm(
            data={
                'name': 'Invalid Extension',
                'extension': 'A12',
                'department': '',
                'order': 0,
                'is_active': 'on',
            }
        )
        self.assertFalse(invalid_form.is_valid())
        self.assertIn('extension', invalid_form.errors)

        delete_url = reverse('directory_employees_delete', args=[employee.pk])
        response = self.client.post(delete_url)
        self.assertRedirects(response, reverse('directory_employees_list'))
        self.assertFalse(
            DirectoryEmployee.objects.filter(pk=employee.pk).exists()
        )


class OrganizationStructureTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='organization-editor',
            password='test-password',
        )
        self.structure = OrganizationStructure.objects.get(pk=1)
        self.navbar = Navbar.objects.create(name='Arab Invest')
        self.item = NavigationItem.objects.create(
            navbar=self.navbar,
            name='Organization Structure',
            item_type='page',
        )
        self.page = NavigationPage.objects.create(
            navigation_item=self.item,
            heading='Arab Invest',
            content='Organization Structure',
        )

    def test_initial_hierarchy_matches_supplied_organization(self):
        expected = {
            'Support Services': [
                'Human Resources',
                'Information Technology',
                'Administration',
                'Procurement',
            ],
            'Investment': [
                'Public Markets',
                'Private Markets',
                'Investment Support',
            ],
            'Finance': [
                'Financial Planning & Reporting',
                'Financial Control',
                'Investment Operations',
            ],
            'Internal Audit': [],
            'Governance, Risk & Compliance': [
                'Governance & Compliance',
                'Risk Management',
            ],
            'Strategy & Planning': [
                'Strategy',
                'PR & Communications',
            ],
            'Legal': [],
            'CEO Office': [
                'Board Management',
                'Office Management',
            ],
        }

        departments = list(
            Department.objects.filter(
                structure=self.structure
            ).order_by('order', 'name')
        )
        self.assertEqual(
            [department.name for department in departments],
            list(expected),
        )
        for department in departments:
            self.assertEqual(
                list(
                    department.subdepartments.values_list(
                        'name',
                        flat=True,
                    )
                ),
                expected[department.name],
            )

    def test_frontend_uses_active_database_hierarchy_and_navigation_link(self):
        self.structure.heading = 'Chief Executive'
        self.structure.save()

        finance = Department.objects.get(
            structure=self.structure,
            name='Finance',
        )
        finance.name = 'Finance and Reporting'
        finance.order = 1
        finance.save()

        Subdepartment.objects.create(
            department=finance,
            name='Newly Managed Finance Team',
            order=1,
        )
        inactive_department = Department.objects.get(
            structure=self.structure,
            name='Internal Audit',
        )
        inactive_department.is_active = False
        inactive_department.save()

        response = self.client.get(
            reverse('page_detail', args=[self.page.pk])
        )
        self.assertContains(response, 'Chief Executive')
        self.assertContains(response, 'Finance and Reporting')
        self.assertContains(response, 'Newly Managed Finance Team')
        self.assertNotContains(response, 'Internal Audit')

        section_response = self.client.get(
            reverse('navbar_detail', args=[self.navbar.pk])
        )
        self.assertContains(
            section_response,
            reverse('page_detail', args=[self.page.pk]),
        )
        self.assertContains(section_response, 'Organization Structure')

    def test_dashboard_management_crud_and_department_assignment(self):
        management_url = reverse('organization_structure_management')
        response = self.client.get(management_url)
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={management_url}",
        )

        self.client.force_login(self.user)
        response = self.client.get(management_url)
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            reverse('organization_structure_edit'),
            {
                'heading': 'Chief Executive',
                'is_active': 'on',
                'order': '0',
            },
        )
        self.assertRedirects(response, management_url)
        self.structure.refresh_from_db()
        self.assertEqual(self.structure.heading, 'Chief Executive')

        department_response = self.client.post(
            reverse('organization_departments_add'),
            {
                'name': 'Structure Test Department',
                'structure': str(self.structure.pk),
                'order': '9',
                'is_active': 'on',
            },
        )
        self.assertRedirects(
            department_response,
            reverse('organization_departments_list'),
        )
        department = Department.objects.get(
            structure=self.structure,
            name='Structure Test Department',
        )

        subdepartment_response = self.client.post(
            reverse('organization_subdepartments_add'),
            {
                'department': str(department.pk),
                'name': 'Structure Test Subdepartment',
                'order': '1',
                'is_active': 'on',
            },
        )
        self.assertRedirects(
            subdepartment_response,
            reverse('organization_subdepartments_list'),
        )
        subdepartment = Subdepartment.objects.get(
            department=department,
            name='Structure Test Subdepartment',
        )

        department_edit_response = self.client.post(
            reverse('organization_departments_edit', args=[department.pk]),
            {
                'name': 'Updated Structure Department',
                'structure': str(self.structure.pk),
                'order': '10',
                'is_active': 'on',
            },
        )
        self.assertRedirects(
            department_edit_response,
            reverse('organization_departments_list'),
        )
        department.refresh_from_db()
        self.assertEqual(department.name, 'Updated Structure Department')

        subdepartment_edit_response = self.client.post(
            reverse('organization_subdepartments_edit', args=[subdepartment.pk]),
            {
                'department': str(department.pk),
                'name': 'Updated Structure Subdepartment',
                'order': '2',
                'is_active': 'on',
            },
        )
        self.assertRedirects(
            subdepartment_edit_response,
            reverse('organization_subdepartments_list'),
        )
        subdepartment.refresh_from_db()
        self.assertEqual(
            subdepartment.name,
            'Updated Structure Subdepartment',
        )

        other_structure = OrganizationStructure.objects.create(
            heading='Other Structure',
            order=1,
        )
        unrelated_department = Department.objects.create(
            structure=other_structure,
            name='Unrelated Department',
        )
        invalid_subdepartment_form = SubdepartmentForm(
            data={
                'department': str(unrelated_department.pk),
                'name': 'Invalidly Assigned Subdepartment',
                'order': '1',
                'is_active': 'on',
            }
        )
        self.assertFalse(invalid_subdepartment_form.is_valid())
        self.assertIn('department', invalid_subdepartment_form.errors)

        delete_response = self.client.post(
            reverse('organization_departments_delete', args=[department.pk])
        )
        self.assertRedirects(
            delete_response,
            reverse('organization_departments_list'),
        )
        self.assertFalse(
            Subdepartment.objects.filter(pk=subdepartment.pk).exists()
        )


class PublicRelationsArchiveTests(TestCase):
    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.user = get_user_model().objects.create_user(
            username='pr-editor',
            password='test-password',
        )
        self.navbar = Navbar.objects.create(name='PR')
        self.annual_reports = PRDocumentCategory.objects.get(
            name='Annual Reports'
        )

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def make_image(self, name='cover.png', color='green'):
        image_bytes = io.BytesIO()
        Image.new('RGB', (40, 60), color=color).save(image_bytes, format='PNG')
        return SimpleUploadedFile(
            name,
            image_bytes.getvalue(),
            content_type='image/png',
        )

    def make_pdf(self, name='report.pdf', content=b'%PDF-1.4 report content'):
        return SimpleUploadedFile(
            name,
            content,
            content_type='application/pdf',
        )

    def create_document(self, *, title='Annual Report 2025', published=False):
        return PRDocument.objects.create(
            category=self.annual_reports,
            title=title,
            publication_year=2025,
            cover_image=self.make_image(),
            document_file=self.make_pdf(),
            is_published=published,
        )

    def test_pr_section_is_landing_page_and_reports_item_opens_archive(self):
        reports = NavigationItem.objects.create(
            navbar=self.navbar,
            name='Reports',
            item_type='link',
            order=3,
        )
        NavigationLink.objects.create(
            navigation_item=reports,
            name='Reports',
            url='https://example.com/reports',
        )
        newsletter = NavigationItem.objects.create(
            navbar=self.navbar,
            name='Newsletter',
            item_type='document',
            order=2,
        )
        NavigationDocument.objects.create(
            navigation_item=newsletter,
            name='Monthly Newsletter',
            document=self.make_pdf('newsletter.pdf'),
        )

        response = self.client.get(
            reverse('navbar_detail', args=[self.navbar.pk])
        )

        # /section/<PR>/ is now the landing page (PDF page 7).
        self.assertTemplateUsed(response, 'frontend/navigation_section.html')
        self.assertTemplateNotUsed(response, 'frontend/public_relations.html')
        self.assertContains(
            response,
            '<h1 id="navbar-section-title">Public Relations</h1>',
            html=True,
        )
        self.assertContains(response, 'Newsletter')
        self.assertContains(response, newsletter.navigation_document.document.url)
        self.assertContains(response, 'class="nav-group is-active"')
        # The "Reports" item opens the archive instead of its stored link.
        self.assertContains(response, f'href="{reverse("pr_reports")}"')
        self.assertNotContains(response, 'https://example.com/reports')
        self.assertNotContains(response, 'pr-document-card')

        archive = self.client.get(reverse('pr_reports'))
        self.assertEqual(reverse('pr_reports'), '/public-relations/reports/')
        self.assertTemplateUsed(archive, 'frontend/public_relations.html')
        self.assertContains(archive, 'Annual Reports')
        self.assertContains(archive, 'Quarterly Briefs')
        self.assertContains(archive, 'Financial Statements')
        # "Public Relations" stays highlighted in the shared header.
        self.assertContains(archive, 'class="nav-group is-active"')
        self.assertNotContains(archive, 'Other Public Relations resources')
        # The left "Annual Report <year>" block comes from its database record.
        self.assertContains(archive, 'id="pr-feature-title"')
        self.assertContains(archive, 'data-pr-feature-language="en"')
        # No reports yet: the grid shows its empty state.
        self.assertContains(archive, 'No reports have been published in this category yet.')
        self.assertNotContains(archive, 'id="pr-no-results" hidden')
        self.assertNotContains(archive, 'data-pr-card')

    def test_reports_archive_requires_an_active_pr_navbar(self):
        self.navbar.is_active = False
        self.navbar.save()
        self.assertEqual(self.client.get(reverse('pr_reports')).status_code, 404)

    def test_reports_item_outside_pr_navbar_keeps_its_own_link(self):
        other = Navbar.objects.create(name='GRC')
        reports = NavigationItem.objects.create(
            navbar=other,
            name='Reports',
            item_type='link',
        )
        NavigationLink.objects.create(
            navigation_item=reports,
            name='Reports',
            url='https://example.com/grc-reports',
        )
        response = self.client.get(reverse('navbar_detail', args=[other.pk]))
        self.assertContains(response, 'https://example.com/grc-reports')
        self.assertNotContains(response, f'href="{reverse("pr_reports")}"')

    def test_dashboard_manages_documents_with_single_sources(self):
        management_url = reverse('public_relations_management')
        response = self.client.get(management_url)
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={management_url}",
        )

        self.client.force_login(self.user)
        management_response = self.client.get(management_url)
        self.assertContains(management_response, 'Public Relations Archive')
        self.assertContains(management_response, 'Manage categories')
        response = self.client.post(
            reverse('pr_document_categories_add'),
            {
                'name': 'PR Test Category',
                'order': '3',
                'is_active': 'on',
            },
        )
        self.assertRedirects(response, reverse('pr_document_categories_list'))
        test_category = PRDocumentCategory.objects.get(name='PR Test Category')

        response = self.client.post(
            reverse('pr_documents_add'),
            {
                'category': str(test_category.pk),
                'title': 'Managed Report 2025',
                'publication_year': '2025',
                'cover_image': self.make_image(),
                'document_file': self.make_pdf(),
                'order': '1',
            },
        )
        self.assertRedirects(response, reverse('pr_documents_list'))
        document = PRDocument.objects.get(title='Managed Report 2025')
        self.assertTrue(
            (Path(self.media_dir.name) / document.cover_image.name).is_file()
        )
        self.assertContains(
            self.client.get(
                reverse('pr_documents_edit', args=[document.pk])
            ),
            'Current report cover',
        )

        edit_response = self.client.post(
            reverse('pr_documents_edit', args=[document.pk]),
            {
                'category': str(test_category.pk),
                'title': document.title,
                'publication_year': str(document.publication_year),
                'order': str(document.order),
                'is_published': 'on',
            },
        )
        self.assertRedirects(edit_response, reverse('pr_documents_list'))
        document.refresh_from_db()
        self.assertTrue(document.is_published)

        original_cover = document.cover_image.name
        original_pdf = document.document_file.name
        response = self.client.post(
            reverse('pr_documents_edit', args=[document.pk]),
            {
                'category': str(test_category.pk),
                'title': document.title,
                'publication_year': str(document.publication_year),
                'cover_image': self.make_image('replacement-cover.png', 'blue'),
                'document_file': self.make_pdf(
                    'replacement-report.pdf',
                    b'%PDF-1.7 replacement content',
                ),
                'order': str(document.order),
                'is_published': 'on',
            },
        )
        self.assertRedirects(response, reverse('pr_documents_list'))
        document.refresh_from_db()
        self.assertNotEqual(document.cover_image.name, original_cover)
        self.assertNotEqual(document.document_file.name, original_pdf)

        response = self.client.post(
            reverse('pr_documents_add'),
            {
                'category': str(test_category.pk),
                'title': 'External Report 2025',
                'publication_year': '2025',
                'cover_image': self.make_image('external-cover.png', 'blue'),
                'external_url': 'https://example.com/report.pdf',
                'order': '2',
                'is_published': 'on',
            },
        )
        self.assertRedirects(response, reverse('pr_documents_list'))
        external_document = PRDocument.objects.get(
            title='External Report 2025',
        )
        no_source_document = PRDocument.objects.create(
            category=test_category,
            title='Report Without Source',
            publication_year=2025,
            cover_image=self.make_image('no-source-cover.png', 'red'),
            is_published=True,
        )

        response = self.client.get(reverse('pr_reports'))
        self.assertContains(response, document.title)
        self.assertContains(response, external_document.title)
        self.assertContains(response, no_source_document.title)
        # Year ranges come from the data: only 2025 exists, so one range.
        self.assertContains(response, 'data-pr-year="2025-2029"')
        self.assertContains(response, '>2025-2029</button>', html=False)
        self.assertNotContains(response, 'data-pr-year="2020-2024"')
        self.assertContains(
            response,
            reverse('pr_document_file', args=[document.pk, 'en', 'download']),
        )
        self.assertContains(response, external_document.external_url)
        self.assertContains(response, 'data-pr-card')
        # A report without any file offers no language and no link.
        self.assertNotContains(
            response,
            reverse('pr_document_file', args=[no_source_document.pk, 'en', 'open']),
        )
        self.assertEqual(
            self.client.get(
                reverse('pr_document_file', args=[no_source_document.pk, 'en', 'open'])
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(document.cover_image.url).status_code,
            200,
        )

        download_response = self.client.get(
            reverse('pr_document_download', args=[document.pk])
        )
        self.assertEqual(download_response.status_code, 200)
        self.assertIn(
            'attachment',
            download_response['Content-Disposition'],
        )

        external_response = self.client.get(
            reverse('pr_document_download', args=[external_document.pk])
        )
        self.assertRedirects(
            external_response,
            external_document.external_url,
            fetch_redirect_response=False,
        )

        category_delete_response = self.client.post(
            reverse('pr_document_categories_delete', args=[test_category.pk])
        )
        self.assertRedirects(
            category_delete_response,
            reverse('pr_document_categories_list'),
        )
        self.assertTrue(
            PRDocumentCategory.objects.filter(pk=test_category.pk).exists()
        )

        self.client.post(
            reverse('pr_documents_delete', args=[document.pk])
        )
        self.assertFalse(PRDocument.objects.filter(pk=document.pk).exists())

        self.client.post(
            reverse('pr_documents_delete', args=[external_document.pk])
        )
        self.client.post(
            reverse('pr_documents_delete', args=[no_source_document.pk])
        )
        self.client.post(
            reverse('pr_document_categories_delete', args=[test_category.pk])
        )
        self.assertFalse(
            PRDocumentCategory.objects.filter(pk=test_category.pk).exists()
        )

    def test_unpublished_files_are_not_public_and_upload_validation_is_strict(self):
        document = self.create_document()

        self.assertEqual(
            self.client.get(
                reverse('pr_document_download', args=[document.pk])
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(document.document_file.url).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(document.cover_image.url).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                reverse('pr_document_cover', args=[document.pk])
            ).status_code,
            404,
        )

        self.client.force_login(self.user)
        self.assertEqual(
            self.client.get(document.document_file.url).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(document.cover_image.url).status_code,
            200,
        )

        invalid_pdf_form = PRDocumentForm(
            data={
                'category': str(self.annual_reports.pk),
                'title': 'Invalid PDF',
                'publication_year': '2025',
                'order': '0',
            },
            files={
                'cover_image': self.make_image(),
                'document_file': self.make_pdf(
                    'invalid.pdf',
                    b'not actually a pdf',
                ),
            },
        )
        self.assertFalse(invalid_pdf_form.is_valid())
        self.assertIn('document_file', invalid_pdf_form.errors)

        unsafe_url_form = PRDocumentForm(
            data={
                'category': str(self.annual_reports.pk),
                'title': 'Unsafe URL',
                'publication_year': '2025',
                'external_url': 'javascript:alert(1)',
                'order': '0',
            },
            files={'cover_image': self.make_image()},
        )
        self.assertFalse(unsafe_url_form.is_valid())
        self.assertIn('external_url', unsafe_url_form.errors)

        both_sources_form = PRDocumentForm(
            data={
                'category': str(self.annual_reports.pk),
                'title': 'Two Sources',
                'publication_year': '2025',
                'external_url': 'https://example.com/report.pdf',
                'order': '0',
            },
            files={
                'cover_image': self.make_image(),
                'document_file': self.make_pdf(),
            },
        )
        self.assertFalse(both_sources_form.is_valid())
        self.assertIn('external_url', both_sources_form.errors)


def _png(name='image.png', color='green'):
    image_bytes = io.BytesIO()
    Image.new('RGB', (40, 30), color=color).save(image_bytes, format='PNG')
    return SimpleUploadedFile(name, image_bytes.getvalue(), content_type='image/png')


def _pdf(name='file.pdf'):
    return SimpleUploadedFile(name, b'%PDF-1.4 test', content_type='application/pdf')


class PublicRelationsReportsRebuildTests(TestCase):
    """Categories with slugs, English/Arabic PDFs and data-driven year filters."""

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.user = get_user_model().objects.create_user(
            username='pr-rebuild', password='test-password',
        )
        Navbar.objects.create(name='PR')
        self.annual = PRDocumentCategory.objects.get(name='Annual Reports')
        self.quarterly = PRDocumentCategory.objects.get(name='Quarterly Briefs')

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def image(self, name='cover.png'):
        data = io.BytesIO()
        Image.new('RGB', (40, 60), color='green').save(data, format='PNG')
        return SimpleUploadedFile(name, data.getvalue(), content_type='image/png')

    def pdf(self, name='report.pdf', content=b'%PDF-1.4 english'):
        return SimpleUploadedFile(name, content, content_type='application/pdf')

    def report(self, category, title, year, *, en=True, ar=False, published=True):
        return PRDocument.objects.create(
            category=category,
            title=title,
            publication_year=year,
            cover_image=self.image(),
            document_file=self.pdf() if en else '',
            arabic_document_file=self.pdf('ar.pdf', b'%PDF-1.4 arabic') if ar else '',
            is_published=published,
        )

    def test_existing_categories_have_slugs_and_new_ones_get_unique_slugs(self):
        self.assertEqual(self.annual.slug, 'annual-reports')
        self.client.force_login(self.user)
        response = self.client.post(reverse('pr_document_categories_add'), {
            'name': 'Annual Reports Archive', 'slug': '', 'order': '4', 'is_active': 'on',
        })
        self.assertRedirects(response, reverse('pr_document_categories_list'))
        self.assertTrue(PRDocumentCategory.objects.filter(slug='annual-reports-archive').exists())
        duplicate = self.client.post(reverse('pr_document_categories_add'), {
            'name': 'Other', 'slug': 'annual-reports', 'order': '5', 'is_active': 'on',
        })
        self.assertEqual(duplicate.status_code, 200)
        self.assertFalse(PRDocumentCategory.objects.filter(name='Other').exists())

    def test_dashboard_uploads_english_and_arabic_pdfs(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('pr_documents_add'), {
            'category': str(self.annual.pk),
            'title': 'Bilingual Report',
            'publication_year': '2021',
            'description': 'Both languages',
            'cover_image': self.image(),
            'document_file': self.pdf(),
            'arabic_document_file': self.pdf('arabic.pdf', b'%PDF-1.4 arabic'),
            'order': '0',
            'is_published': 'on',
        })
        self.assertRedirects(response, reverse('pr_documents_list'))
        document = PRDocument.objects.get(title='Bilingual Report')
        self.assertTrue(document.has_english_pdf)
        self.assertTrue(document.has_arabic_pdf)

        bad = self.client.post(reverse('pr_documents_add'), {
            'category': str(self.annual.pk),
            'title': 'Bad Arabic',
            'publication_year': '2021',
            'cover_image': self.image(),
            'arabic_document_file': SimpleUploadedFile('x.pdf', b'not a pdf'),
            'order': '0',
        })
        self.assertEqual(bad.status_code, 200)
        self.assertFalse(PRDocument.objects.filter(title='Bad Arabic').exists())

        listing = self.client.get(reverse('pr_documents_list'))
        self.assertContains(listing, 'AR PDF')
        self.assertContains(listing, 'Delete the report')

    def test_tiles_link_to_available_pdf_and_file_views(self):
        both = self.report(self.annual, 'Both', 2024, en=True, ar=True)
        arabic_only = self.report(self.annual, 'Arabic Only', 2023, en=False, ar=True)
        no_pdf = self.report(self.annual, 'No PDF', 2022, en=False, ar=False)
        page = self.client.get(reverse('pr_reports'))
        # English is preferred; an Arabic-only report links to its Arabic PDF.
        self.assertContains(page, reverse('pr_document_file', args=[both.pk, 'en', 'open']))
        self.assertContains(page, reverse('pr_document_file', args=[both.pk, 'en', 'download']))
        self.assertContains(page, reverse('pr_document_file', args=[arabic_only.pk, 'ar', 'open']))
        self.assertNotContains(page, reverse('pr_document_file', args=[arabic_only.pk, 'en', 'open']))
        self.assertNotContains(page, reverse('pr_document_file', args=[no_pdf.pk, 'en', 'open']))
        self.assertContains(page, 'No PDF (2022) – PDF not available yet')

        opened = self.client.get(reverse('pr_document_file', args=[both.pk, 'en', 'open']))
        self.assertEqual(opened.status_code, 200)
        self.assertTrue(opened['Content-Disposition'].startswith('inline'))
        downloaded = self.client.get(reverse('pr_document_file', args=[both.pk, 'ar', 'download']))
        self.assertTrue(downloaded['Content-Disposition'].startswith('attachment'))
        self.assertEqual(b''.join(downloaded.streaming_content), b'%PDF-1.4 arabic')

        for language, mode in (('fr', 'open'), ('en', 'print')):
            self.assertEqual(self.client.get(
                reverse('pr_document_file', args=[both.pk, language, mode])
            ).status_code, 404)
        self.assertEqual(self.client.get(
            reverse('pr_document_file', args=[arabic_only.pk, 'en', 'open'])
        ).status_code, 404)
        # Arabic PDFs go through the same protected-media check.
        self.assertEqual(self.client.get(both.arabic_document_file.url).status_code, 200)

    def test_missing_file_on_disk_is_hidden_and_returns_404(self):
        document = self.report(self.annual, 'Lost File', 2024, en=True, ar=True)
        Path(document.document_file.path).unlink()
        self.assertEqual(self.client.get(
            reverse('pr_document_file', args=[document.pk, 'en', 'open'])
        ).status_code, 404)
        page = self.client.get(reverse('pr_reports'))
        # The tile falls back to the Arabic PDF that is still on disk.
        self.assertNotContains(page, reverse('pr_document_file', args=[document.pk, 'en', 'open']))
        self.assertContains(page, reverse('pr_document_file', args=[document.pk, 'ar', 'open']))

    def test_year_ranges_come_from_data_and_keep_category(self):
        self.report(self.annual, 'Old', 2012)
        self.report(self.annual, 'New', 2025)
        self.report(self.quarterly, 'Brief', 2021)
        self.report(self.annual, 'Draft', 2003, published=False)
        page = self.client.get(reverse('pr_reports'))
        keys = [r['key'] for r in page.context['year_ranges']]
        self.assertEqual(keys, ['2010-2014', '2020-2024', '2025-2029'])
        self.assertNotIn('2000-2004', keys)
        self.assertEqual(page.context['year_ranges'][-1]['label'], '2025-2029')
        # A report with a new year adds its range automatically.
        self.report(self.annual, 'Older', 2007)
        keys = [r['key'] for r in self.client.get(reverse('pr_reports')).context['year_ranges']]
        self.assertEqual(keys[0], '2005-2009')

        filtered = self.client.get(reverse('pr_reports'), {
            'category': 'quarterly-briefs', 'year': '2020-2024',
        })
        self.assertEqual(filtered.context['selected_category'], 'quarterly-briefs')
        self.assertEqual(filtered.context['selected_year'], '2020-2024')
        self.assertContains(filtered, 'data-category="quarterly-briefs"')
        self.assertTrue(filtered.context['has_visible'])
        # A range with no reports in the chosen category falls back to All.
        other = self.client.get(reverse('pr_reports'), {
            'category': 'quarterly-briefs', 'year': '2010-2014',
        })
        self.assertEqual(other.context['selected_year'], 'all')
        self.assertNotContains(page, 'Draft')

    def test_inactive_category_and_its_reports_are_hidden(self):
        document = self.report(self.quarterly, 'Hidden Brief', 2024)
        self.quarterly.is_active = False
        self.quarterly.save()
        page = self.client.get(reverse('pr_reports'))
        self.assertNotContains(page, 'data-pr-category="quarterly-briefs"')
        self.assertNotContains(page, 'Hidden Brief')
        self.assertEqual(self.client.get(
            reverse('pr_document_file', args=[document.pk, 'en', 'open'])
        ).status_code, 404)


class PRAnnualReportFeatureTests(TestCase):
    """The dynamic "Annual Report <year>" block: one year, two names, two images."""

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.user = get_user_model().objects.create_user(username='pr-feature', password='x')
        Navbar.objects.create(name='PR')
        self.url = reverse('pr_annual_report_edit')

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def image(self, name, color):
        data = io.BytesIO()
        Image.new('RGB', (30, 20), color=color).save(data, format='PNG')
        return SimpleUploadedFile(name, data.getvalue(), content_type='image/png')

    def save(self, **changes):
        feature = PRAnnualReportFeature.objects.get()
        data = {
            'year': feature.year,
            'english_title': feature.english_title,
            'arabic_title': feature.arabic_title,
        }
        data.update(changes)
        return self.client.post(self.url, data)

    def test_migration_creates_exactly_one_record_and_a_second_is_refused(self):
        self.assertEqual(PRAnnualReportFeature.objects.count(), 1)
        feature = PRAnnualReportFeature.objects.get()
        self.assertEqual((feature.year, feature.english_title, feature.arabic_title), (2025, 'Annual Report', 'التقرير السنوي'))
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError), transaction.atomic():
            PRAnnualReportFeature.objects.create(year=2030)

    def test_dashboard_requires_login(self):
        self.assertRedirects(self.client.get(self.url), f"{reverse('login')}?next={self.url}")

    def test_dashboard_updates_year_titles_and_each_image_independently(self):
        self.client.force_login(self.user)
        form = self.client.get(self.url)
        self.assertContains(form, 'name="english_image"')
        self.assertContains(form, 'name="arabic_image"')
        self.assertNotContains(form, 'english_image-clear')
        self.assertNotContains(form, 'arabic_image-clear')

        response = self.save(
            year=2026,
            english_title='Annual Report',
            arabic_title='التقرير السنوي',
            english_image=self.image('en.png', 'green'),
            arabic_image=self.image('ar.png', 'red'),
        )
        self.assertRedirects(response, reverse('public_relations_management'))
        feature = PRAnnualReportFeature.objects.get()
        english, arabic = feature.english_image.name, feature.arabic_image.name
        self.assertEqual(feature.year, 2026)

        page = self.client.get(reverse('pr_reports'))
        self.assertContains(page, 'Annual Report 2026')
        self.assertContains(page, 'data-heading="التقرير السنوي 2026"')
        self.assertNotContains(page, 'Annual Report 2025')
        en_bytes = b''.join(self.client.get(reverse('pr_annual_report_image', args=['en'])).streaming_content)
        ar_bytes = b''.join(self.client.get(reverse('pr_annual_report_image', args=['ar'])).streaming_content)
        self.assertEqual(en_bytes, feature.english_image.open('rb').read())
        self.assertEqual(ar_bytes, feature.arabic_image.open('rb').read())
        self.assertNotEqual(en_bytes, ar_bytes)

        # Replacing only the Arabic image keeps the English one, and vice versa.
        self.save(arabic_image=self.image('ar2.png', 'blue'))
        feature.refresh_from_db()
        self.assertEqual(feature.english_image.name, english)
        self.assertNotEqual(feature.arabic_image.name, arabic)
        self.save(english_image=self.image('en2.png', 'yellow'))
        feature.refresh_from_db()
        self.assertNotEqual(feature.english_image.name, english)
        self.assertTrue(feature.arabic_image.name.endswith('.png'))
        # Saving without files keeps both images.
        before = (feature.english_image.name, feature.arabic_image.name)
        self.save(year=2027)
        feature.refresh_from_db()
        self.assertEqual((feature.english_image.name, feature.arabic_image.name), before)
        self.assertEqual(feature.year, 2027)

        self.assertEqual(self.save(year=25).status_code, 200)
        self.assertEqual(self.save(english_image=SimpleUploadedFile('x.png', b'not an image')).status_code, 200)
        self.assertEqual(PRAnnualReportFeature.objects.count(), 1)

    def test_missing_image_is_handled_and_only_two_languages_exist(self):
        page = self.client.get(reverse('pr_reports'))
        # The temporary media folder has no files: no broken image, a message instead.
        self.assertContains(page, 'Image not uploaded yet.')
        self.assertEqual(page.content.decode().count('data-pr-feature-language='), 2)
        self.assertEqual(self.client.get(reverse('pr_annual_report_image', args=['en'])).status_code, 404)
        self.assertEqual(self.client.get(reverse('pr_annual_report_image', args=['fr'])).status_code, 404)


class SectionPageDesignTests(TestCase):
    """Section pages restyled to the PDF design (pages 1, 4–7, 9)."""

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.navbar = Navbar.objects.create(name='Human Resources', image=_png())

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def item(self, name, item_type, parent=None, **kwargs):
        return NavigationItem.objects.create(
            navbar=self.navbar, parent=parent, name=name, item_type=item_type, **kwargs
        )

    def test_rows_groups_and_every_item_type_render(self):
        group = self.item('HR Operations', 'child', order=1)
        link = self.item('Recruitment Request', 'link', parent=group)
        NavigationLink.objects.create(
            navigation_item=link, name='Recruitment', url='https://example.com/recruit'
        )
        self.item('Hidden Child', 'link', parent=group, is_active=False)
        document = self.item('HR Queries', 'document', order=2)
        NavigationDocument.objects.create(
            navigation_item=document, name='Queries', document=_pdf('queries.pdf')
        )
        image = self.item('Org Poster', 'image', order=3)
        NavigationImage.objects.create(
            navigation_item=image, name='Poster', image=_png('poster.png')
        )
        url_item = self.item('Explore', 'url', order=4)
        self.item('Not Configured Yet', 'link', order=5)
        self.item('Inactive Top Item', 'link', order=6, is_active=False)

        response = self.client.get(reverse('navbar_detail', args=[self.navbar.pk]))

        self.assertTemplateUsed(response, 'frontend/navigation_section.html')
        self.assertContains(response, '<span class="consolidated-section-eyebrow">Arab Invest Intranet</span>', html=True)
        self.assertContains(response, f'src="{self.navbar.image.url}"')
        self.assertContains(response, '<details class="consolidated-group">')
        self.assertContains(response, 'https://example.com/recruit')
        self.assertContains(response, document.navigation_document.document.url)
        self.assertContains(response, image.navigation_image.image.url)
        self.assertContains(response, reverse('navigation_detail', args=[url_item.pk]))
        self.assertContains(response, 'consolidated-resource consolidated-resource-empty')
        self.assertNotContains(response, 'Hidden Child')
        self.assertNotContains(response, 'Inactive Top Item')
        self.assertContains(response, 'css/site.css?v=25')

    def test_page_item_still_shows_its_content_and_resources(self):
        page_item = self.item('Governance, Risk, and Compliance', 'page')
        page = NavigationPage.objects.create(
            navigation_item=page_item, heading='GRC', content='Policy overview text'
        )
        PageDocument.objects.create(page=page, name='Board Code of Conduct', document=_pdf())
        PageLink.objects.create(page=page, name='StarCompliance', url='https://example.com/star')

        response = self.client.get(reverse('navbar_detail', args=[self.navbar.pk]))

        self.assertContains(response, 'consolidated-group consolidated-page-group')
        self.assertContains(response, 'Policy overview text')
        self.assertContains(response, 'Board Code of Conduct')
        self.assertContains(response, 'https://example.com/star')

    def test_section_without_image_has_no_image_element(self):
        self.navbar.image.delete(save=True)
        response = self.client.get(reverse('navbar_detail', args=[self.navbar.pk]))
        self.assertNotContains(response, 'consolidated-section-image')


class DashboardScreensTests(TestCase):
    """Every CMS list, create and edit screen loads, and every delete works."""

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.user = get_user_model().objects.create_user(username='editor', password='pw')
        self.client.force_login(self.user)
        self.objects = self.make_objects()

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def make_objects(self, suffix=''):
        navbar = Navbar.objects.create(name=f'Section{suffix}')
        group = NavigationItem.objects.create(navbar=navbar, name=f'Group{suffix}', item_type='child')
        page_item = NavigationItem.objects.create(navbar=navbar, name=f'Page{suffix}', item_type='page')
        page = NavigationPage.objects.create(navigation_item=page_item, heading=f'Heading{suffix}')
        doc_item = NavigationItem.objects.create(navbar=navbar, name=f'Doc{suffix}', item_type='document')
        link_item = NavigationItem.objects.create(navbar=navbar, name=f'Link{suffix}', item_type='link')
        image_item = NavigationItem.objects.create(navbar=navbar, name=f'Img{suffix}', item_type='image')
        banner = Banner.objects.create(title=f'Banner{suffix}')
        structure = OrganizationStructure.objects.order_by('order', 'pk').first()
        department = Department.objects.create(structure=structure, name=f'Dept{suffix}')
        category = PRDocumentCategory.objects.create(name=f'Category{suffix}')
        return {
            'navbar': navbar,
            'navigation': group,
            'page': page,
            'banner': banner,
            'banner_button': BannerButton.objects.create(
                banner=banner, text='Go', button_type='url', url='https://example.com'
            ),
            'news': News.objects.create(heading=f'News{suffix}', paragraph='Text', date=date(2025, 1, 1)),
            'directory_employees': DirectoryEmployee.objects.create(
                name=f'Employee{suffix}', extension=f'9{len(suffix)}1'
            ),
            'organization_departments': department,
            'organization_subdepartments': Subdepartment.objects.create(
                department=department, name=f'Sub{suffix}'
            ),
            'pr_document_categories': category,
            'pr_documents': PRDocument.objects.create(
                category=category, title=f'Report{suffix}', publication_year=2024,
                cover_image=_png('cover.png'), document_file=_pdf('report.pdf'),
            ),
            'page_documents': PageDocument.objects.create(page=page, name='PD', document=_pdf()),
            'page_links': PageLink.objects.create(page=page, name='PL', url='https://example.com'),
            'page_images': PageImage.objects.create(page=page, name='PI', image=_png()),
            'navigation_documents': NavigationDocument.objects.create(
                navigation_item=doc_item, name='ND', document=_pdf()
            ),
            'navigation_links': NavigationLink.objects.create(
                navigation_item=link_item, name='NL', url='https://example.com'
            ),
            'navigation_images': NavigationImage.objects.create(
                navigation_item=image_item, name='NI', image=_png()
            ),
        }

    def assertLoads(self, url):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, url)

    def test_every_list_create_and_edit_screen_loads(self):
        o = self.objects
        for name in [
            'dashboard', 'corporate_directory_management', 'public_relations_management',
            'organization_structure_management', 'organization_structure_edit', 'search',
            'navbars', 'navbar_add', 'navigation_list', 'navigation_add', 'page_list', 'page_add',
            'banner_list', 'banner_add', 'news_list', 'news_add', 'profile', 'settings',
        ]:
            self.assertLoads(reverse(name))
        self.assertLoads(reverse('search') + '?q=Section')
        self.assertLoads(reverse('banner_list') + '?placement=corporate_directory')
        self.assertLoads(reverse('news_list') + '?placement=corporate_directory')
        self.assertLoads(reverse('navbar_edit', args=[o['navbar'].pk]))
        self.assertLoads(reverse('navigation_edit', args=[o['navigation'].pk]))
        self.assertLoads(reverse('navigation_child_add', args=[o['navigation'].pk]))
        self.assertLoads(reverse('page_edit', args=[o['page'].pk]))
        self.assertLoads(reverse('banner_edit', args=[o['banner'].pk]))
        self.assertLoads(reverse('banner_buttons', args=[o['banner'].pk]))
        self.assertLoads(reverse('banner_button_add', args=[o['banner'].pk]))
        self.assertLoads(reverse('banner_button_edit', args=[o['banner_button'].pk]))
        self.assertLoads(reverse('banner_preview', args=[o['banner'].pk]))
        self.assertLoads(reverse('news_edit', args=[o['news'].pk]))
        for key in [
            'directory_employees', 'organization_departments', 'organization_subdepartments',
            'pr_document_categories', 'pr_documents', 'page_documents', 'page_links',
            'page_images', 'navigation_documents', 'navigation_links', 'navigation_images',
        ]:
            self.assertLoads(reverse(f'{key}_list'))
            self.assertLoads(reverse(f'{key}_add'))
            self.assertLoads(reverse(f'{key}_edit', args=[o[key].pk]))

    def test_every_delete_removes_the_record_and_is_logged(self):
        o = self.objects
        deletes = [
            ('banner_button_delete', o['banner_button']),
            ('news_delete', o['news']),
            ('banner_delete', o['banner']),
        ]
        for key in [
            'page_documents', 'page_links', 'page_images', 'navigation_documents',
            'navigation_links', 'navigation_images', 'pr_documents', 'pr_document_categories',
            'organization_subdepartments', 'organization_departments', 'directory_employees',
        ]:
            deletes.append((f'{key}_delete', o[key]))
        deletes += [
            ('page_delete', o['page']),
            ('navigation_delete', o['navigation']),
            ('navbar_delete', o['navbar']),
        ]
        for name, obj in deletes:
            url = reverse(name, args=[obj.pk])
            self.assertEqual(self.client.get(url).status_code in (302, 405), True, url)
            self.assertTrue(type(obj).objects.filter(pk=obj.pk).exists(), f'GET deleted {url}')
            response = self.client.post(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertFalse(type(obj).objects.filter(pk=obj.pk).exists(), url)
        self.assertGreaterEqual(
            ActivityLog.objects.filter(action='deleted').count(), len(deletes)
        )

    def test_category_with_documents_cannot_be_deleted(self):
        category = self.objects['pr_document_categories']
        self.client.post(reverse('pr_document_categories_delete', args=[category.pk]))
        self.assertTrue(PRDocumentCategory.objects.filter(pk=category.pk).exists())

    def test_screens_require_login(self):
        self.client.logout()
        for name in ['dashboard', 'navigation_list', 'pr_documents_list', 'page_add']:
            url = reverse(name)
            self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")



class DashboardAttachedResourceLinksTests(TestCase):
    """Files and links attached to navigation items are reachable from the dashboard."""

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.client.force_login(get_user_model().objects.create_user(username='admin2', password='pw'))
        self.navbar = Navbar.objects.create(name='Arab Invest')

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def test_sidebar_lists_navigation_documents_links_and_images(self):
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, f'href="{reverse("navigation_documents_list")}"')
        self.assertContains(response, f'href="{reverse("navigation_links_list")}"')
        self.assertContains(response, f'href="{reverse("navigation_images_list")}"')

    def test_tree_offers_edit_for_attached_resources_and_add_otherwise(self):
        attached = NavigationItem.objects.create(navbar=self.navbar, name='Company Information', item_type='document')
        document = NavigationDocument.objects.create(navigation_item=attached, name='Company brief', document=_pdf())
        link_item = NavigationItem.objects.create(navbar=self.navbar, name='Service Desk', item_type='link')
        link = NavigationLink.objects.create(navigation_item=link_item, name='Desk', url='https://example.com')
        image_item = NavigationItem.objects.create(navbar=self.navbar, name='Poster', item_type='image')
        image = NavigationImage.objects.create(navigation_item=image_item, name='Poster', image=_png())
        page_item = NavigationItem.objects.create(navbar=self.navbar, name='Directory', item_type='page')
        page = NavigationPage.objects.create(navigation_item=page_item, heading='Directory')
        NavigationItem.objects.create(navbar=self.navbar, name='Policy without file', item_type='document')

        response = self.client.get(reverse('navigation_list'))

        self.assertContains(response, f'href="{reverse("navigation_documents_edit", args=[document.pk])}">Edit document</a>')
        self.assertContains(response, f'href="{reverse("navigation_links_edit", args=[link.pk])}">Edit link</a>')
        self.assertContains(response, f'href="{reverse("navigation_images_edit", args=[image.pk])}">Edit image</a>')
        self.assertContains(response, f'href="{reverse("page_edit", args=[page.pk])}">Edit page</a>')
        self.assertContains(response, f'href="{reverse("navigation_documents_add")}">+ Document</a>', count=1)
        self.assertNotContains(response, '+ Link</a>')
        self.assertNotContains(response, '+ Image</a>')
        self.assertNotContains(response, '+ Page</a>')

    def test_replacing_the_file_from_the_edit_screen_updates_the_record(self):
        item = NavigationItem.objects.create(navbar=self.navbar, name='Company Information', item_type='document')
        document = NavigationDocument.objects.create(navigation_item=item, name='Company brief', document=_pdf('Company_Brief_V5.pdf'))
        response = self.client.post(
            reverse('navigation_documents_edit', args=[document.pk]),
            {'navigation_item': item.pk, 'name': 'Company brief', 'order': 0,
             'document': _pdf('Company_Brief_V6.pdf')},
        )
        self.assertEqual(response.status_code, 302)
        document.refresh_from_db()
        self.assertTrue(document.document.name.endswith('Company_Brief_V6.pdf'))
        section = self.client.get(reverse('navbar_detail', args=[self.navbar.pk]))
        self.assertContains(section, document.document.url)


class EmailContentTypeTests(TestCase):
    """NavigationEmail / PageEmail follow the document/link/image workflow."""

    def setUp(self):
        from .models import NavigationEmail, PageEmail
        self.NavigationEmail, self.PageEmail = NavigationEmail, PageEmail
        self.navbar = Navbar.objects.create(name='IT', order=1)
        self.item = NavigationItem.objects.create(navbar=self.navbar, name='IT Support', item_type='email')
        self.page_item = NavigationItem.objects.create(navbar=self.navbar, name='Help', item_type='page', order=2)
        self.page = NavigationPage.objects.create(navigation_item=self.page_item, heading='Help Desk')
        self.client.force_login(get_user_model().objects.create_user(username='mailadmin', password='pw'))

    def nav_data(self, **kw):
        d = {'navigation_item': self.item.pk, 'name': 'IT Support', 'email': 'it@arabinvest.example',
             'subject': '', 'body': '', 'order': 0}
        d.update(kw)
        return d

    def page_data(self, **kw):
        d = {'page': self.page.pk, 'name': 'Help desk', 'email': 'help@arabinvest.example',
             'subject': '', 'body': '', 'order': 0}
        d.update(kw)
        return d

    def test_navigation_email_create_edit_and_duplicate_blocked(self):
        r = self.client.post(reverse('navigation_emails_add'), self.nav_data())
        self.assertRedirects(r, reverse('navigation_emails_list'))
        email = self.NavigationEmail.objects.get(navigation_item=self.item)
        r = self.client.post(reverse('navigation_emails_edit', args=[email.pk]),
                             self.nav_data(email='support@arabinvest.example', subject='Laptop & VPN',
                                           body='Hello,\nmy laptop needs help.'))
        self.assertEqual(r.status_code, 302)
        email.refresh_from_db()
        self.assertEqual(email.email, 'support@arabinvest.example')
        self.assertEqual(email.subject, 'Laptop & VPN')
        # A second email on the same menu item is rejected by the form.
        r = self.client.post(reverse('navigation_emails_add'), self.nav_data(name='Other'))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'already exists')
        self.assertEqual(self.NavigationEmail.objects.filter(navigation_item=self.item).count(), 1)

    def test_invalid_address_and_wrong_item_type_rejected(self):
        r = self.client.post(reverse('navigation_emails_add'), self.nav_data(email='not-an-email'))
        self.assertEqual(r.status_code, 200)
        r = self.client.post(reverse('navigation_emails_add'), self.nav_data(navigation_item=self.page_item.pk))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(self.NavigationEmail.objects.exists())

    def test_tree_shows_add_then_edit_email(self):
        tree = self.client.get(reverse('navigation_list'))
        self.assertContains(tree, reverse('navigation_emails_add') + '">+ Email</a>')
        email = self.NavigationEmail.objects.create(navigation_item=self.item, name='IT', email='it@arabinvest.example')
        tree = self.client.get(reverse('navigation_list'))
        self.assertContains(tree, reverse('navigation_emails_edit', args=[email.pk]))
        self.assertContains(tree, 'Edit email</a>')
        self.assertContains(tree, 'badge t-email')

    def test_page_email_create_edit_reorder_delete(self):
        self.client.post(reverse('page_emails_add'), self.page_data(name='B desk', order=1))
        self.client.post(reverse('page_emails_add'), self.page_data(name='A desk', order=2))
        self.assertEqual([e.name for e in self.page.emails.all()], ['B desk', 'A desk'])
        first = self.page.emails.get(name='A desk')
        r = self.client.post(reverse('page_emails_edit', args=[first.pk]),
                             self.page_data(name='A desk', email='new@arabinvest.example', order=0))
        self.assertEqual(r.status_code, 302)
        self.assertEqual([e.name for e in self.page.emails.all()], ['A desk', 'B desk'])
        self.assertEqual(self.page.emails.get(name='A desk').email, 'new@arabinvest.example')
        r = self.client.post(reverse('page_emails_delete', args=[first.pk]))
        self.assertRedirects(r, reverse('page_emails_list'))
        self.assertEqual(list(self.page.emails.values_list('name', flat=True)), ['B desk'])
        self.assertTrue(ActivityLog.objects.filter(action='deleted', object_type='PageEmail').exists())

    def test_mailto_url_is_encoded(self):
        email = self.PageEmail(page=self.page, name='x', email='hr.team@arabinvest.example',
                               subject='Leave request & "approval"', body='Dear HR,\nLine 2?=#')
        self.assertEqual(
            email.mailto_url,
            'mailto:hr.team@arabinvest.example?subject=Leave%20request%20%26%20%22approval%22'
            '&body=Dear%20HR%2C%0D%0ALine%202%3F%3D%23',
        )
        self.assertEqual(self.PageEmail(page=self.page, name='x', email='a@b.example').mailto_url, 'mailto:a@b.example')

    def test_frontend_renders_escaped_mailto(self):
        self.NavigationEmail.objects.create(navigation_item=self.item, name='IT Support',
                                            email='it@arabinvest.example', subject='A & B <x>')
        self.PageEmail.objects.create(page=self.page, name='Help desk', email='help@arabinvest.example', subject='Hi there')
        section = self.client.get(reverse('navbar_detail', args=[self.navbar.pk]))
        self.assertContains(section, 'href="mailto:it@arabinvest.example?subject=A%20%26%20B%20%3Cx%3E"')
        self.assertContains(section, 'href="mailto:help@arabinvest.example?subject=Hi%20there"')
        page = self.client.get(reverse('page_detail', args=[self.page.pk]))
        self.assertContains(page, 'href="mailto:help@arabinvest.example?subject=Hi%20there"')
        detail = self.client.get(reverse('navigation_detail', args=[self.item.pk]))
        self.assertEqual(detail.status_code, 302)
        self.assertTrue(detail['Location'].startswith('mailto:it@arabinvest.example?subject='))

    def test_login_required(self):
        email = self.PageEmail.objects.create(page=self.page, name='x', email='a@b.example')
        self.client.logout()
        for name, args in [('page_emails_list', []), ('page_emails_add', []), ('page_emails_edit', [email.pk]),
                           ('navigation_emails_list', []), ('navigation_emails_add', [])]:
            r = self.client.get(reverse(name, args=args))
            self.assertEqual(r.status_code, 302, name)
            self.assertIn('/login', r['Location'], name)
        r = self.client.post(reverse('page_emails_delete', args=[email.pk]))
        self.assertEqual(r.status_code, 302)
        self.assertTrue(self.PageEmail.objects.filter(pk=email.pk).exists())

    def test_dashboard_screens_render(self):
        email = self.PageEmail.objects.create(page=self.page, name='x', email='a@b.example', subject='S')
        nav = self.NavigationEmail.objects.create(navigation_item=self.item, name='IT', email='it@b.example')
        for name, args in [('page_emails_list', []), ('page_emails_add', []), ('page_emails_edit', [email.pk]),
                           ('navigation_emails_list', []), ('navigation_emails_add', []),
                           ('navigation_emails_edit', [nav.pk])]:
            self.assertEqual(self.client.get(reverse(name, args=args)).status_code, 200, name)
        self.assertContains(self.client.get(reverse('page_emails_list')), 'href="mailto:a@b.example?subject=S"')
        self.assertContains(self.client.get(reverse('navigation_emails_edit', args=[nav.pk])), 'Edit navigation email')

    def test_container_with_attached_page_lists_page_emails_on_section(self):
        # Mirrors GRC: a Child / Container item that also has a page attached.
        group = NavigationItem.objects.create(navbar=self.navbar, name='GRC group', item_type='child', order=3)
        NavigationItem.objects.create(navbar=self.navbar, parent=group, name='Policy A', item_type='document')
        grc_page = NavigationPage.objects.create(navigation_item=group, heading='GRC')
        self.PageEmail.objects.create(page=grc_page, name='Compliance Officer', email='compliance@arabinvest.example', subject='Question')
        section = self.client.get(reverse('navbar_detail', args=[self.navbar.pk])).content.decode()
        group_html = section[section.index('<span>GRC group</span>'):]
        group_html = group_html[:group_html.index('</details>')]
        self.assertIn('Policy A', group_html)
        self.assertIn('href="mailto:compliance@arabinvest.example?subject=Question"', group_html)
        self.assertEqual(section.count('mailto:compliance@arabinvest.example'), 1)


class PageBackgroundImageTests(TestCase):
    """Optional background images on every frontend page type except the homepage."""

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.user = get_user_model().objects.create_user(username='bg-editor', password='test-password')
        self.client.force_login(self.user)
        self.navbar = Navbar.objects.create(name='Arab Invest', order=1)
        self.pr_navbar = Navbar.objects.create(name='PR', order=2)
        self.container = NavigationItem.objects.create(navbar=self.navbar, name='Explore', item_type='child')
        self.pages = {}
        for name in ('Corporate Directory', 'Organization Structure', 'Policies'):
            item = NavigationItem.objects.create(navbar=self.navbar, name=name, item_type='page')
            self.pages[name] = NavigationPage.objects.create(navigation_item=item, heading=name)
        OrganizationStructure.objects.create(heading='CEO')

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def page_data(self, page, **extra):
        return {'navigation_item': page.navigation_item_id, 'heading': page.heading, 'content': '', **extra}

    def test_each_page_saves_and_shows_its_own_background(self):
        colours = {'Corporate Directory': 'red', 'Organization Structure': 'blue', 'Policies': 'green'}
        for name, page in self.pages.items():
            response = self.client.post(
                reverse('page_edit', args=[page.pk]),
                self.page_data(page, background_image=_png(f'{name[:4]}.png', colours[name])),
            )
            self.assertRedirects(response, reverse('page_list'))
        urls = set()
        for name, page in self.pages.items():
            page.refresh_from_db()
            self.assertTrue(page.background_image.name.startswith('pages/'))
            self.assertFalse(page.image)
            self.assertTrue((Path(self.media_dir.name) / page.background_image.name).is_file())
            urls.add(page.background_image.url)
            response = self.client.get(reverse('page_detail', args=[page.pk]))
            self.assertContains(response, f"--section-background-image: url('{page.background_image.url}')", count=1)
        self.assertEqual(len(urls), 3)

        self.assertContains(self.client.get(reverse('page_detail', args=[self.pages['Corporate Directory'].pk])),
                            'corporate-directory-main has-background-image')
        self.assertContains(self.client.get(reverse('page_detail', args=[self.pages['Organization Structure'].pk])),
                            'organization-structure-page has-background-image')
        self.assertContains(self.client.get(reverse('page_detail', args=[self.pages['Policies'].pk])),
                            'class="page-background-image"')

        home = self.client.get(reverse('home'))
        self.assertNotContains(home, '--section-background-image')
        self.assertNotContains(home, 'has-background-image')

    def test_replace_keep_and_remove_page_background(self):
        page = self.pages['Policies']
        edit_url = reverse('page_edit', args=[page.pk])
        self.client.post(edit_url, self.page_data(page, background_image=_png('a.png', 'red')))
        page.refresh_from_db()
        first = page.background_image.name
        self.assertContains(self.client.get(edit_url), 'Current background image')

        self.client.post(edit_url, self.page_data(page, background_image=_png('b.png', 'blue')))
        page.refresh_from_db()
        self.assertNotEqual(page.background_image.name, first)
        replaced = page.background_image.name

        self.client.post(edit_url, self.page_data(page, heading='Policies updated'))
        page.refresh_from_db()
        self.assertEqual(page.heading, 'Policies updated')
        self.assertEqual(page.background_image.name, replaced)

        self.client.post(edit_url, self.page_data(page, **{'background_image-clear': 'on'}))
        page.refresh_from_db()
        self.assertFalse(page.background_image)
        response = self.client.get(reverse('page_detail', args=[page.pk]))
        self.assertNotContains(response, 'page-background-image')
        self.assertNotContains(response, '--section-background-image')

    def test_pages_without_background_are_unchanged(self):
        for page in self.pages.values():
            response = self.client.get(reverse('page_detail', args=[page.pk]))
            self.assertNotContains(response, 'has-background-image')
            self.assertNotContains(response, 'page-background-image')
        response = self.client.get(reverse('navigation_detail', args=[self.container.pk]))
        self.assertNotContains(response, 'page-background-image')
        self.assertNotContains(self.client.get(reverse('pr_reports')), 'has-background-image')

    def test_navigation_container_background_via_navigation_form(self):
        edit_url = reverse('navigation_edit', args=[self.container.pk])
        self.assertContains(self.client.get(edit_url), 'Background Image (Optional)')
        response = self.client.post(edit_url, {
            'navbar': self.navbar.pk, 'parent': '', 'name': 'Explore', 'item_type': 'child',
            'order': 0, 'is_active': 'on', 'background_image': _png('nav.png', 'purple'),
        })
        self.assertEqual(response.status_code, 302)
        self.container.refresh_from_db()
        self.assertTrue(self.container.background_image.name.startswith('navigation-images/'))
        response = self.client.get(reverse('navigation_detail', args=[self.container.pk]))
        self.assertContains(response, f"--section-background-image: url('{self.container.background_image.url}')")

    def test_pr_reports_page_uses_pr_navbar_background(self):
        self.pr_navbar.background_image = _png('pr.png', 'orange')
        self.pr_navbar.save()
        response = self.client.get(reverse('pr_reports'))
        self.assertContains(response, 'pr-page has-background-image')
        self.assertContains(response, f"--section-background-image: url('{self.pr_navbar.background_image.url}')", count=1)

    def test_organization_dashboard_links_to_page_background(self):
        page = self.pages['Organization Structure']
        response = self.client.get(reverse('organization_structure_management'))
        self.assertContains(response, 'No background image has been uploaded.')
        self.assertContains(response, reverse('page_edit', args=[page.pk]))
        response = self.client.get(reverse('corporate_directory_management'))
        self.assertContains(response, 'Manage page, image and background')


class NavbarDescriptionTests(TestCase):
    """The optional introductory paragraph below the section heading (Navbar.description)."""

    def setUp(self):
        self.user = get_user_model().objects.create_user(username='intro-editor', password='test-password')
        self.client.force_login(self.user)
        self.navbar = Navbar.objects.create(name='Administration', order=4)
        self.section_url = reverse('navbar_detail', args=[self.navbar.pk])

    def form_data(self, **extra):
        return {'name': self.navbar.name, 'url': '', 'order': self.navbar.order, 'is_active': 'on', **extra}

    def test_paragraph_saved_in_dashboard_is_shown_below_heading(self):
        edit_url = reverse('navbar_edit', args=[self.navbar.pk])
        self.assertContains(self.client.get(edit_url), 'Introductory paragraph')
        response = self.client.post(edit_url, self.form_data(description='Submit administrative requests.'))
        self.assertRedirects(response, reverse('navbars'))
        self.navbar.refresh_from_db()
        self.assertEqual(self.navbar.description, 'Submit administrative requests.')

        html = self.client.get(self.section_url).content.decode()
        self.assertIn('<p class="consolidated-section-intro">Submit administrative requests.</p>', html)
        self.assertLess(html.index('id="navbar-section-title"'), html.index('consolidated-section-intro'))
        self.assertIn('consolidated-section-heading has-intro', html)

        self.client.post(edit_url, self.form_data(description='Updated paragraph.'))
        self.assertContains(self.client.get(self.section_url), 'Updated paragraph.')
        self.assertNotContains(self.client.get(self.section_url), 'Submit administrative requests.')

    def test_empty_or_blank_description_renders_no_paragraph(self):
        for value in ('', '   \n  '):
            self.navbar.description = value
            self.navbar.save()
            response = self.client.get(self.section_url)
            self.assertNotContains(response, 'consolidated-section-intro')
            self.assertNotContains(response, 'has-intro')

    def test_each_navbar_shows_its_own_paragraph(self):
        other = Navbar.objects.create(name='IT', order=8, description='Contact the IT Service Desk.')
        self.navbar.description = 'Submit administrative requests.'
        self.navbar.save()
        self.assertContains(self.client.get(self.section_url), 'Submit administrative requests.')
        self.assertNotContains(self.client.get(self.section_url), 'Contact the IT Service Desk.')
        self.assertContains(self.client.get(reverse('navbar_detail', args=[other.pk])), 'Contact the IT Service Desk.')


class PublicRelationsIntroTests(TestCase):
    """The reports page heading and intro paragraph come from the "PR" Navbar record."""

    def setUp(self):
        self.navbar = Navbar.objects.create(name='PR', order=5, description='Reports and newsletters from Public Relations.')

    def test_heading_and_description_come_from_pr_navbar(self):
        html = self.client.get(reverse('pr_reports')).content.decode()
        self.assertIn('<h1>Public Relations</h1>', html)
        self.assertIn('<p class="pr-intro-description">Reports and newsletters from Public Relations.</p>', html)
        self.assertLess(html.index('<h1>Public Relations</h1>'), html.index('pr-intro-description'))
        self.assertIn('pr-intro has-description', html)
        # The same record feeds the PR section page.
        self.assertContains(self.client.get(reverse('navbar_detail', args=[self.navbar.pk])),
                            'Reports and newsletters from Public Relations.')

    def test_updated_description_is_shown_and_empty_hides_paragraph(self):
        self.navbar.description = 'Updated introduction.'
        self.navbar.save()
        self.assertContains(self.client.get(reverse('pr_reports')), 'Updated introduction.')
        self.navbar.description = '  '
        self.navbar.save()
        response = self.client.get(reverse('pr_reports'))
        self.assertNotContains(response, 'pr-intro-description')
        self.assertNotContains(response, 'has-description')
        self.assertContains(response, '<h1>Public Relations</h1>')


class PublicRelationsDashboardPageSettingsTests(TestCase):
    """Dashboard > Public Relations edits the existing "PR" Navbar's description and background image."""

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.user = get_user_model().objects.create_user(username='pr-editor', password='test-password')
        self.client.force_login(self.user)
        self.pr = Navbar.objects.create(name='PR', order=5, description='Original introduction.')
        self.url = reverse('public_relations_management')

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def test_dashboard_shows_multipart_form_with_current_values(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'enctype="multipart/form-data"')
        self.assertContains(response, 'Original introduction.')
        self.assertContains(response, 'name="background_image"')
        self.assertContains(response, 'No background image uploaded.')

    def test_save_description_and_image_updates_both_pr_pages(self):
        response = self.client.post(self.url, {'description': 'New introduction.', 'background_image': _png('bg.png')})
        self.assertRedirects(response, self.url)
        self.pr.refresh_from_db()
        self.assertEqual(Navbar.objects.filter(name='PR').count(), 1)
        self.assertEqual(self.pr.description, 'New introduction.')
        self.assertTrue((Path(self.media_dir.name) / self.pr.background_image.name).is_file())
        background = f"--section-background-image: url('{self.pr.background_image.url}')"
        for page in (reverse('pr_reports'), reverse('navbar_detail', args=[self.pr.pk])):
            response = self.client.get(page)
            self.assertContains(response, 'New introduction.')
            self.assertContains(response, background)
        self.assertContains(self.client.get(self.url), f'src="{self.pr.background_image.url}"')

    def test_keep_and_remove_background_image(self):
        self.client.post(self.url, {'description': 'Intro.', 'background_image': _png('bg.png')})
        self.pr.refresh_from_db()
        stored = self.pr.background_image.name
        self.client.post(self.url, {'description': 'Intro two.'})
        self.pr.refresh_from_db()
        self.assertEqual(self.pr.background_image.name, stored)
        self.client.post(self.url, {'description': 'Intro two.', 'background_image-clear': 'on'})
        self.pr.refresh_from_db()
        self.assertFalse(self.pr.background_image)
        self.assertNotContains(self.client.get(reverse('pr_reports')), '--section-background-image')

    def test_invalid_image_is_rejected_without_saving(self):
        response = self.client.post(self.url, {
            'description': 'Should not save.',
            'background_image': SimpleUploadedFile('x.txt', b'not an image', content_type='text/plain'),
        })
        self.assertEqual(response.status_code, 200)
        self.pr.refresh_from_db()
        self.assertEqual(self.pr.description, 'Original introduction.')

    def test_without_pr_navbar_nothing_is_created(self):
        self.pr.delete()
        response = self.client.get(self.url)
        self.assertContains(response, 'No “PR” navbar found')
        self.client.post(self.url, {'description': 'x'})
        self.assertFalse(Navbar.objects.filter(name='PR').exists())


class PRAnnualReportPdfTests(TestCase):
    """English and Arabic PDFs on the existing Annual Report record."""

    def setUp(self):
        self.media_dir = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.client.force_login(get_user_model().objects.create_user(username='ar-editor', password='x'))
        Navbar.objects.get_or_create(name='PR')
        # The single Annual Report row may already exist (seeded); never create a second one.
        self.feature = PRAnnualReportFeature.objects.first() or PRAnnualReportFeature(year=2024)
        self.feature.year, self.feature.english_title, self.feature.arabic_title = 2024, 'Annual Report', 'التقرير السنوي'
        self.feature.save()
        self.url = reverse('pr_annual_report_edit')

    def tearDown(self):
        self.media_override.disable()
        self.media_dir.cleanup()

    def _pdf(self, name, text=b'report'):
        return SimpleUploadedFile(name, b'%PDF-1.4\n' + text + b'\n%%EOF', content_type='application/pdf')

    def _post(self, **files):
        data = {'year': 2024, 'english_title': 'Annual Report', 'arabic_title': 'التقرير السنوي'}
        data.update(files)
        return self.client.post(self.url, data)

    def test_form_has_both_pdf_fields(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'name="english_pdf"')
        self.assertContains(response, 'name="arabic_pdf"')
        self.assertContains(response, 'No English PDF uploaded yet.')

    def test_upload_independently_retain_and_replace(self):
        self._post(english_pdf=self._pdf('en.pdf'))
        self._post(arabic_pdf=self._pdf('ar.pdf'))
        self.feature.refresh_from_db()
        english, arabic = self.feature.english_pdf.name, self.feature.arabic_pdf.name
        self.assertTrue(english.endswith('en.pdf') and arabic.endswith('ar.pdf'))
        self._post()
        self.feature.refresh_from_db()
        self.assertEqual((self.feature.english_pdf.name, self.feature.arabic_pdf.name), (english, arabic))
        self._post(english_pdf=self._pdf('en-v2.pdf'))
        self.feature.refresh_from_db()
        self.assertTrue(self.feature.english_pdf.name.endswith('en-v2.pdf'))
        self.assertEqual(self.feature.arabic_pdf.name, arabic)
        self.assertEqual(PRAnnualReportFeature.objects.count(), 1)

    def test_rejects_non_pdf_and_oversized(self):
        for bad in (SimpleUploadedFile('a.txt', b'text', content_type='text/plain'),
                    SimpleUploadedFile('fake.pdf', b'not a pdf', content_type='application/pdf'),
                    SimpleUploadedFile('big.pdf', b'%PDF-1.4\n' + b'0' * (8 * 1024 * 1024), content_type='application/pdf')):
            self.assertEqual(self._post(english_pdf=bad).status_code, 200)
        self.feature.refresh_from_db()
        self.assertFalse(self.feature.english_pdf)

    def test_reports_page_links_follow_language(self):
        self._post(english_pdf=self._pdf('en.pdf', b'english'))
        html = self.client.get(reverse('pr_reports')).content.decode()
        self.assertIn('data-pdf-open="/public-relations/annual-report/en/pdf/open/', html)
        self.assertIn('data-pdf-open=""', html)  # Arabic has no PDF
        self.assertIn('id="pr-feature-pdf-open" href="/public-relations/annual-report/en/pdf/open/', html)
        response = self.client.get(reverse('pr_annual_report_pdf', args=['en', 'download']))
        self.assertIn('attachment', response['Content-Disposition'])
        self.assertEqual(self.client.get(reverse('pr_annual_report_pdf', args=['ar', 'open'])).status_code, 404)

    def test_no_pdf_hides_links(self):
        html = self.client.get(reverse('pr_reports')).content.decode()
        self.assertIn('id="pr-feature-pdf" hidden', html)
        self.assertNotIn('/annual-report/en/pdf/', html)
