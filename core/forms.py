from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from .models import *

class Base(forms.ModelForm):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        for n,f in self.fields.items():
            if isinstance(f.widget,forms.CheckboxInput): f.widget.attrs['class']='form-check'
            elif isinstance(f.widget,forms.Select): f.widget.attrs['class']='form-select'
            else: f.widget.attrs['class']='form-control'


def background_image_field(where):
    """The optional page background image upload, shared by every page-type form.

    Uses the existing image preview (dashboard.js) and the preview block in
    dashboard/form.html, which is keyed on the field name 'background_image'.
    """
    return forms.ImageField(
        label='Background Image (Optional)',
        required=False,
        help_text=f'Optional. Shown as the background of {where}. Leave empty to keep the standard look.',
        widget=forms.ClearableFileInput(
            attrs={
                'accept': 'image/*',
                'data-section-image-input': '',
                'data-preview-target': 'background-image-preview',
                'data-preview-label': 'background-image-preview-label',
                'data-current-label': 'Current background image',
                'data-empty-label': 'No background image uploaded.',
            }
        ),
    )


class NavbarForm(Base):
    image = forms.ImageField(
        label='Section image',
        required=False,
        help_text='Optional image shown below the section heading.',
        widget=forms.ClearableFileInput(
            attrs={
                'accept': 'image/*',
                'data-section-image-input': '',
                'data-preview-target': 'section-image-preview',
                'data-preview-label': 'section-image-preview-label',
                'data-current-label': 'Current section image',
                'data-empty-label': 'No section image uploaded.',
            }
        ),
    )

    background_image = background_image_field('this section page')

    class Meta:
        model = Navbar
        fields = ['name', 'description', 'url', 'order', 'is_active', 'image', 'background_image']
        labels = {'description': 'Introductory paragraph'}
        help_texts = {'description': 'Optional. One or two short sentences shown below the section heading. Leave empty to show no paragraph.'}
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}


class NavigationItemForm(Base):
    background_image = background_image_field('this item’s page (used by Child / Container items)')

    class Meta:
        model = NavigationItem

        fields = [
            "navbar",
            "parent",
            "name",
            "item_type",
            "order",
            "is_active",
            "background_image",
        ]

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.fields["parent"].required = False

        self.fields["parent"].queryset = (
            NavigationItem.objects
            .filter(
                item_type="child",
                is_active=True
            )
            .select_related("navbar")
            .order_by(
                "navbar__name",
                "order",
                "name"
            )
        )

        if self.instance.pk:
            self.fields["parent"].queryset = (
                self.fields["parent"].queryset
                .exclude(pk=self.instance.pk)
            )
                    
class NavigationPageForm(Base):
    image = forms.ImageField(
        label='Page image',
        required=False,
        help_text='Optional image shown on the page.',
        widget=forms.ClearableFileInput(
            attrs={
                'accept': 'image/*',
                'data-section-image-input': '',
                'data-preview-target': 'page-image-preview',
                'data-preview-label': 'page-image-preview-label',
                'data-current-label': 'Current page image',
                'data-empty-label': 'No page image uploaded.',
            }
        ),
    )

    background_image = background_image_field('this page')

    class Meta: model=NavigationPage; fields=['navigation_item','heading','content','image','background_image']; widgets={'content':forms.Textarea(attrs={'rows':14})}
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw); self.fields['navigation_item'].queryset=NavigationItem.objects.filter(item_type='page').order_by('navbar__name','name')
class PageDocumentForm(Base):
    class Meta: model=PageDocument; fields=['page','name','document','order']
class PageLinkForm(Base):
    class Meta: model=PageLink; fields=['page','name','url','order']
class PageImageForm(Base):
    class Meta: model=PageImage; fields=['page','name','image','order']
class NavigationDocumentForm(Base):
    class Meta: model=NavigationDocument; fields=['navigation_item','name','document','order']
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        queryset = NavigationItem.objects.filter(item_type='document')
        if self.instance.pk:
            queryset = queryset | NavigationItem.objects.filter(
                pk=self.instance.navigation_item_id
            )
        self.fields['navigation_item'].queryset = queryset
class NavigationLinkForm(Base):
    class Meta: model=NavigationLink; fields=['navigation_item','name','url','order']
    def __init__(self,*a,**kw): super().__init__(*a,**kw); self.fields['navigation_item'].queryset=NavigationItem.objects.filter(item_type='link')
class NavigationImageForm(Base):
    class Meta: model=NavigationImage; fields=['navigation_item','name','image','order']
    def __init__(self,*a,**kw): super().__init__(*a,**kw); self.fields['navigation_item'].queryset=NavigationItem.objects.filter(item_type='image')
class PageEmailForm(Base):
    class Meta:
        model = PageEmail
        fields = ['page', 'name', 'email', 'subject', 'body', 'order']
        labels = {'email': 'Email address', 'body': 'Message'}
        help_texts = {
            'name': 'Text visitors click, e.g. "Contact IT Support".',
            'subject': 'Optional. Pre-fills the subject line.',
            'body': 'Optional. Pre-fills the message.',
        }
        widgets = {'body': forms.Textarea(attrs={'rows': 6})}

class NavigationEmailForm(Base):
    class Meta:
        model = NavigationEmail
        fields = ['navigation_item', 'name', 'email', 'subject', 'body', 'order']
        labels = {'email': 'Email address', 'body': 'Message'}
        help_texts = {
            'subject': 'Optional. Pre-fills the subject line.',
            'body': 'Optional. Pre-fills the message.',
        }
        widgets = {'body': forms.Textarea(attrs={'rows': 6})}

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        queryset = NavigationItem.objects.filter(item_type='email')
        if self.instance.pk:
            queryset = queryset | NavigationItem.objects.filter(
                pk=self.instance.navigation_item_id
            )
        self.fields['navigation_item'].queryset = queryset
class BannerForm(Base):
    class Meta: model=Banner; fields=['title','description','image','order','is_active','placement']; widgets={'description':forms.Textarea(attrs={'rows':8})}
class BannerButtonForm(Base):
    class Meta: model=BannerButton; fields=['banner','text','button_type','is_main','order','is_active','url','page','document','image','email']
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw); self.fields['page'].queryset=NavigationPage.objects.select_related('navigation_item').all()
class NewsForm(Base):
    class Meta: model=News; fields=['heading','paragraph','image','date','link','order','is_active','placement']; widgets={'paragraph':forms.Textarea(attrs={'rows':8}),'date':forms.DateInput(attrs={'type':'date'})}


class DirectoryEmployeeForm(Base):
    class Meta:
        model = DirectoryEmployee
        fields = [
            'name',
            'extension',
            'department',
            'order',
            'is_active',
        ]


class OrganizationStructureForm(Base):
    class Meta:
        model = OrganizationStructure
        fields = ['heading', 'is_active', 'order']


class DepartmentForm(Base):
    class Meta:
        model = Department
        fields = ['name', 'structure', 'order', 'is_active']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['structure'].queryset = OrganizationStructure.objects.order_by(
            'order',
            'pk',
        )


class SubdepartmentForm(Base):
    class Meta:
        model = Subdepartment
        fields = ['department', 'name', 'order', 'is_active']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        structure = OrganizationStructure.objects.order_by(
            'order',
            'pk',
        ).first()
        departments = Department.objects.none()
        if structure:
            departments = Department.objects.filter(
                structure=structure
            )
        self.fields['department'].queryset = departments.order_by(
            'order',
            'name',
        )


class PRDocumentCategoryForm(Base):
    class Meta:
        model = PRDocumentCategory
        fields = ['name', 'slug', 'description', 'order', 'is_active']
        labels = {'order': 'Display order', 'is_active': 'Active (shown as a tab on the website)'}
        help_texts = {
            'order': 'Lower numbers appear first in the category tabs.',
            'description': 'Optional. Internal note or short description of this category.',
        }
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['slug'].required = False

    def clean_slug(self):
        slug = self.cleaned_data.get('slug') or ''
        if not slug:
            name = self.cleaned_data.get('name') or self.data.get('name') or ''
            slug = unique_pr_category_slug(name, exclude_pk=self.instance.pk)
        return slug


class PRDocumentForm(Base):
    cover_image = forms.ImageField(
        label='Report cover image',
        help_text='Upload the real cover/preview image (maximum 8 MB).',
        widget=forms.ClearableFileInput(
            attrs={
                'accept': 'image/*',
                'data-section-image-input': '',
                'data-preview-target': 'pr-cover-preview',
                'data-preview-label': 'pr-cover-preview-label',
                'data-current-label': 'Current report cover',
                'data-empty-label': 'No report cover uploaded.',
            }
        ),
    )
    document_file = forms.FileField(
        label='English PDF',
        required=False,
        help_text='Optional. PDF up to 25 MB. Shown as the "English" option on the website.',
        widget=forms.ClearableFileInput(attrs={'accept': '.pdf,application/pdf'}),
    )
    arabic_document_file = forms.FileField(
        label='Arabic PDF',
        required=False,
        help_text='Optional. PDF up to 25 MB. Shown as the "Arabic" option on the website.',
        widget=forms.ClearableFileInput(attrs={'accept': '.pdf,application/pdf'}),
    )

    class Meta:
        model = PRDocument
        fields = [
            'category',
            'title',
            'publication_year',
            'description',
            'cover_image',
            'document_file',
            'arabic_document_file',
            'external_url',
            'order',
            'is_published',
        ]
        labels = {
            'publication_year': 'Publication year',
            'external_url': 'External English link (instead of an English PDF)',
            'order': 'Display order',
            'is_published': 'Active (shown on the website)',
        }
        help_texts = {
            'external_url': 'Optional. Use only when the English report is hosted elsewhere; leave empty if you upload an English PDF.',
            'order': 'Lower numbers appear first in the report grid.',
        }
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'publication_year': forms.NumberInput(attrs={'min': 1900, 'max': 2100, 'step': 1, 'placeholder': 'e.g. 2025'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        categories = PRDocumentCategory.objects.filter(is_active=True)
        if self.instance.pk:
            categories = categories | PRDocumentCategory.objects.filter(
                pk=self.instance.category_id
            )
        self.fields['category'].queryset = categories.order_by('order', 'name')

    def clean_cover_image(self):
        image = self.cleaned_data.get('cover_image')
        if image and image.size > 8 * 1024 * 1024:
            raise ValidationError('The report cover image must be 8 MB or smaller.')
        return image

    @staticmethod
    def _validate_pdf(uploaded_file):
        if isinstance(uploaded_file, UploadedFile):
            if uploaded_file.size > 25 * 1024 * 1024:
                raise ValidationError('The PDF file must be 25 MB or smaller.')

            position = uploaded_file.tell()
            signature = uploaded_file.read(1024)
            uploaded_file.seek(position)
            if b'%PDF-' not in signature:
                raise ValidationError('The uploaded file is not a valid PDF.')
        return uploaded_file

    def clean_document_file(self):
        return self._validate_pdf(self.cleaned_data.get('document_file'))

    def clean_arabic_document_file(self):
        return self._validate_pdf(self.cleaned_data.get('arabic_document_file'))

    def clean_publication_year(self):
        year = self.cleaned_data.get('publication_year')
        if year is not None and not 1900 <= year <= 2100:
            raise ValidationError('Enter a four-digit publication year between 1900 and 2100.')
        return year

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('document_file') and cleaned_data.get('external_url'):
            self.add_error(
                'external_url',
                'Use either an English PDF or an external English link, not both.',
            )
        return cleaned_data


class PRNavbarPageForm(Base):
    """Edits the existing "PR" Navbar record from the Public Relations dashboard.

    Only the navbar's own `description` and `background_image` fields; both are
    shown on the PR section page and on the Public Relations reports page.
    """
    background_image = background_image_field('the PR section page and the Public Relations reports page')

    class Meta:
        model = Navbar
        fields = ['description', 'background_image']
        labels = {'description': 'Introductory paragraph (Description)'}
        help_texts = {'description': 'Optional. One or two short sentences shown below the heading on both Public Relations pages. Leave empty to show no paragraph.'}
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}


class PRAnnualReportFeatureForm(Base):
    """The "Annual Report <year>" block: one year, two names, exactly two images.

    Images can only be replaced, never cleared by accident: leaving a file
    input empty keeps the image that is already stored.
    """

    class Meta:
        model = PRAnnualReportFeature
        fields = [
            'year',
            'english_title', 'english_image', 'english_pdf',
            'arabic_title', 'arabic_image', 'arabic_pdf',
        ]
        widgets = {
            'year': forms.NumberInput(attrs={'min': 1900, 'max': 2100}),
            'english_image': forms.FileInput(attrs={'accept': 'image/*'}),
            'arabic_image': forms.FileInput(attrs={'accept': 'image/*'}),
            # PDFs, like the images, can only be replaced: an empty input keeps the stored file.
            'english_pdf': forms.FileInput(attrs={'accept': 'application/pdf,.pdf'}),
            'arabic_pdf': forms.FileInput(attrs={'accept': 'application/pdf,.pdf'}),
            'arabic_title': forms.TextInput(attrs={'dir': 'rtl', 'lang': 'ar'}),
        }
        help_texts = {
            'english_image': 'Shown when the English tab is selected (maximum 8 MB). Leave empty to keep the current image.',
            'arabic_image': 'Shown when the Arabic tab is selected (maximum 8 MB). Leave empty to keep the current image.',
            'english_pdf': 'Optional. PDF only, maximum 8 MB. Offered below the image when the English tab is selected. Leave empty to keep the current PDF.',
            'arabic_pdf': 'Optional. PDF only, maximum 8 MB. Offered below the image when the Arabic tab is selected. Leave empty to keep the current PDF.',
        }

    def _check_size(self, name):
        image = self.cleaned_data.get(name)
        if isinstance(image, UploadedFile) and image.size > 8 * 1024 * 1024:
            raise ValidationError('The image must be 8 MB or smaller.')
        return image

    def clean_english_image(self):
        return self._check_size('english_image')

    def clean_arabic_image(self):
        return self._check_size('arabic_image')

    def _check_pdf(self, name):
        pdf = self.cleaned_data.get(name)
        if isinstance(pdf, UploadedFile):
            if pdf.size > 8 * 1024 * 1024:
                raise ValidationError('The PDF must be 8 MB or smaller.')
            if not pdf.name.lower().endswith('.pdf'):
                raise ValidationError('Upload a PDF file (.pdf).')
            position = pdf.tell()
            signature = pdf.read(1024)
            pdf.seek(position)
            if b'%PDF-' not in signature:
                raise ValidationError('The uploaded file is not a valid PDF.')
        return pdf

    def clean_english_pdf(self):
        return self._check_pdf('english_pdf')

    def clean_arabic_pdf(self):
        return self._check_pdf('arabic_pdf')

