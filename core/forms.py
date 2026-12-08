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

    class Meta:
        model = Navbar
        fields = ['name', 'url', 'order', 'is_active', 'image']


class NavigationItemForm(Base):

    class Meta:
        model = NavigationItem

        fields = [
            "navbar",
            "parent",
            "name",
            "item_type",
            "order",
            "is_active",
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

    class Meta: model=NavigationPage; fields=['navigation_item','heading','content','image']; widgets={'content':forms.Textarea(attrs={'rows':14})}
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
        fields = ['name', 'order', 'is_active']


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
        label='PDF file',
        required=False,
        help_text='Upload a PDF up to 25 MB, or provide an external HTTP/HTTPS URL.',
        widget=forms.ClearableFileInput(attrs={'accept': '.pdf,application/pdf'}),
    )

    class Meta:
        model = PRDocument
        fields = [
            'category',
            'title',
            'publication_year',
            'cover_image',
            'document_file',
            'external_url',
            'order',
            'is_published',
        ]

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

    def clean_document_file(self):
        uploaded_file = self.cleaned_data.get('document_file')
        if isinstance(uploaded_file, UploadedFile):
            if uploaded_file.size > 25 * 1024 * 1024:
                raise ValidationError('The PDF file must be 25 MB or smaller.')

            position = uploaded_file.tell()
            signature = uploaded_file.read(1024)
            uploaded_file.seek(position)
            if b'%PDF-' not in signature:
                raise ValidationError('The uploaded file is not a valid PDF.')
        return uploaded_file

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('document_file') and cleaned_data.get('external_url'):
            self.add_error(
                'external_url',
                'Use either an uploaded PDF or an external URL, not both.',
            )
        return cleaned_data
