from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import (
    FileExtensionValidator,
    MaxValueValidator,
    MinValueValidator,
    RegexValidator,
    URLValidator,
)
from django.db import models
from django.urls import reverse
from urllib.parse import quote

class Stamp(models.Model):
    created_at=models.DateTimeField(auto_now_add=True); updated_at=models.DateTimeField(auto_now=True)
    class Meta: abstract=True

class Navbar(Stamp):
    name=models.CharField(max_length=120); url=models.CharField(max_length=500,blank=True); order=models.PositiveIntegerField(default=0); is_active=models.BooleanField(default=True); image=models.ImageField(upload_to='section-images/',blank=True,null=True)
    background_image=models.ImageField(upload_to='section-images/',blank=True,null=True)
    description=models.TextField(blank=True,default='')
    class Meta: ordering=('order','name')
    def __str__(self): return self.name

class NavigationItem(Stamp):

    TYPES = [
        ('child', 'Child / Container'),
        ('page', 'Page'),
        ('document', 'Document'),
        ('link', 'Link'),
        ('image', 'Image'),
        ('email', 'Email'),
        ('url', 'URL'),
    ]

    navbar = models.ForeignKey(
        Navbar,
        on_delete=models.CASCADE,
        related_name='items'
    )

    parent = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='children'
    )

    name = models.CharField(max_length=180)

    item_type = models.CharField(
        max_length=20,
        choices=TYPES,
        default='child'
    )

    order = models.PositiveIntegerField(default=0)

    is_active = models.BooleanField(default=True)

    background_image = models.ImageField(
        upload_to='navigation-images/',
        blank=True,
        null=True
    )

    class Meta:
        ordering = ('order', 'name')
        indexes = [
            models.Index(
                fields=('navbar', 'parent', 'order'),
                name='nav_tree_idx',
            ),
            models.Index(
                fields=('item_type', 'is_active'),
                name='nav_type_idx',
            ),
        ]

    def __str__(self):
        return self.name

    def clean(self):

        if self.pk and self.parent_id == self.pk:
            raise ValidationError(
                'An item cannot be its own parent.'
            )

        if self.parent and self.parent.navbar_id != self.navbar_id:
            raise ValidationError(
                'Parent must use the same navbar.'
            )

        if self.parent and self.parent.item_type != 'child':
            raise ValidationError(
                'Only Child / Container items can have children.'
            )

    def get_absolute_url(self):
        return reverse(
            'navigation_detail',
            args=[self.pk]
        ) 
    
class NavigationPage(Stamp):
    navigation_item = models.OneToOneField(
        NavigationItem,
        on_delete=models.CASCADE,
        related_name='page'
    )

    heading = models.CharField(max_length=220)
    content = models.TextField(blank=True)
    image = models.ImageField(
        upload_to='pages/',
        blank=True,
        null=True
    )
    background_image = models.ImageField(
        upload_to='pages/',
        blank=True,
        null=True
    )

    def __str__(self):
        return self.heading

class PageDocument(Stamp):
    page=models.ForeignKey(NavigationPage,on_delete=models.CASCADE,related_name='documents'); name=models.CharField(max_length=180); document=models.FileField(upload_to='page-documents/'); order=models.PositiveIntegerField(default=0)
    class Meta: ordering=('order','name')
    def __str__(self): return self.name

class PageLink(Stamp):
    page=models.ForeignKey(NavigationPage,on_delete=models.CASCADE,related_name='links'); name=models.CharField(max_length=180); url=models.URLField(max_length=1000); order=models.PositiveIntegerField(default=0)
    class Meta: ordering=('order','name')
    def __str__(self): return self.name

class PageImage(Stamp):
    page=models.ForeignKey(NavigationPage,on_delete=models.CASCADE,related_name='images'); name=models.CharField(max_length=180); image=models.ImageField(upload_to='page-images/'); order=models.PositiveIntegerField(default=0)
    class Meta: ordering=('order','name')
    def __str__(self): return self.name

class NavigationDocument(Stamp):
    navigation_item=models.OneToOneField(NavigationItem,on_delete=models.CASCADE,related_name='navigation_document'); name=models.CharField(max_length=180); document=models.FileField(upload_to='navigation-documents/'); order=models.PositiveIntegerField(default=0)
    def __str__(self): return self.name

class NavigationLink(Stamp):
    navigation_item=models.OneToOneField(NavigationItem,on_delete=models.CASCADE,related_name='navigation_link'); name=models.CharField(max_length=180); url=models.URLField(max_length=1000); order=models.PositiveIntegerField(default=0)
    def __str__(self): return self.name

class NavigationImage(Stamp):
    navigation_item=models.OneToOneField(NavigationItem,on_delete=models.CASCADE,related_name='navigation_image'); name=models.CharField(max_length=180); image=models.ImageField(upload_to='navigation-images/'); order=models.PositiveIntegerField(default=0)
    def __str__(self): return self.name

def build_mailto(email, subject='', body=''):
    """Return a RFC 6068 mailto: URL with the subject and body percent-encoded."""
    url = 'mailto:' + quote(email or '', safe='@')
    params = []
    if subject:
        params.append('subject=' + quote(subject, safe=''))
    if body:
        # Line breaks in a mailto body must be sent as CRLF (%0D%0A).
        normalized = body.replace('\r\n', '\n').replace('\r', '\n').replace('\n', '\r\n')
        params.append('body=' + quote(normalized, safe=''))
    if params:
        url += '?' + '&'.join(params)
    return url

class EmailContent(Stamp):
    """Fields shared by NavigationEmail and PageEmail (no table of its own)."""
    name = models.CharField(max_length=180)
    email = models.EmailField(max_length=254)
    subject = models.CharField(max_length=255, blank=True)
    body = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        abstract = True

    def __str__(self):
        return self.name

    @property
    def mailto_url(self):
        return build_mailto(self.email, self.subject, self.body)

class PageEmail(EmailContent):
    page = models.ForeignKey(NavigationPage, on_delete=models.CASCADE, related_name='emails')

    class Meta:
        ordering = ('order', 'name')

class NavigationEmail(EmailContent):
    navigation_item = models.OneToOneField(NavigationItem, on_delete=models.CASCADE, related_name='navigation_email')

    class Meta:
        ordering = ('order', 'name')

class DirectoryEmployee(Stamp):
    name = models.CharField(max_length=180)
    extension = models.CharField(
        max_length=10,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[0-9]{1,10}$',
                message='Enter a numeric telephone extension.',
            )
        ],
    )
    department = models.CharField(max_length=120, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('order', 'name')

    def __str__(self):
        return f'{self.name} ({self.extension})'


class OrganizationStructure(Stamp):
    heading = models.CharField(max_length=180, default='CEO')
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ('order', 'pk')

    def __str__(self):
        return self.heading


class Department(Stamp):
    structure = models.ForeignKey(
        OrganizationStructure,
        on_delete=models.CASCADE,
        related_name='departments',
    )
    name = models.CharField(max_length=180)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('order', 'name')
        constraints = [
            models.UniqueConstraint(
                fields=('structure', 'name'),
                name='unique_department_name_per_structure',
            ),
        ]

    def __str__(self):
        return self.name


class Subdepartment(Stamp):
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='subdepartments',
    )
    name = models.CharField(max_length=180)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('order', 'name')
        constraints = [
            models.UniqueConstraint(
                fields=('department', 'name'),
                name='unique_subdepartment_name_per_department',
            ),
        ]

    def __str__(self):
        return self.name


class PRDocumentCategory(Stamp):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(
        max_length=120,
        unique=True,
        help_text='Used in the page address, e.g. annual-reports. Leave blank to create it from the name.',
    )
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('order', 'name')
        verbose_name = 'PR document category'
        verbose_name_plural = 'PR document categories'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_pr_category_slug(self.name, exclude_pk=self.pk)
        super().save(*args, **kwargs)


def unique_pr_category_slug(name, exclude_pk=None):
    from django.utils.text import slugify
    base = slugify(name)[:110] or 'category'
    slug, n = base, 2
    others = PRDocumentCategory.objects.exclude(pk=exclude_pk)
    while others.filter(slug=slug).exists():
        slug, n = f'{base}-{n}', n + 1
    return slug


class PRDocument(Stamp):
    category = models.ForeignKey(
        PRDocumentCategory,
        on_delete=models.PROTECT,
        related_name='documents',
    )
    title = models.CharField(max_length=240)
    publication_year = models.PositiveSmallIntegerField(
        validators=[RegexValidator(r'^[0-9]{4}$', 'Enter a four-digit year.')],
    )
    description = models.TextField(blank=True)
    cover_image = models.ImageField(upload_to='pr-covers/')
    # English PDF (the original single-document field, kept so existing files stay linked).
    document_file = models.FileField(
        'English PDF',
        upload_to='pr-documents/',
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])],
    )
    arabic_document_file = models.FileField(
        'Arabic PDF',
        upload_to='pr-documents/',
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])],
    )
    external_url = models.URLField(
        max_length=1000,
        blank=True,
        validators=[URLValidator(schemes=['http', 'https'])],
    )
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ('order', '-publication_year', 'title')
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(document_file='')
                    | models.Q(external_url='')
                ),
                name='pr_document_has_at_most_one_source',
            ),
        ]

    def __str__(self):
        return f'{self.title} ({self.publication_year})'

    LANGUAGES = {'en': 'document_file', 'ar': 'arabic_document_file'}

    def file_for(self, language):
        """The stored PDF for 'en' or 'ar', or None when absent or missing on disk."""
        field = getattr(self, self.LANGUAGES.get(language, ''), None)
        if not field:
            return None
        try:
            return field if field.storage.exists(field.name) else None
        except Exception:
            return None

    @property
    def has_english_pdf(self):
        return self.file_for('en') is not None

    @property
    def has_arabic_pdf(self):
        return self.file_for('ar') is not None

    def clean(self):
        super().clean()
        has_file = bool(self.document_file)
        has_url = bool(self.external_url)
        if has_file and has_url:
            raise ValidationError(
                'Provide either an uploaded PDF or an external URL, not both.'
            )


class PRAnnualReportFeature(Stamp):
    """The "Annual Report <year>" block on the Public Relations reports page.

    A single record (enforced by the unique ``singleton`` column) with one
    year and exactly two language versions: English and Arabic, each with a
    name and an image. The website heading is "<name> <year>".
    """

    LANGUAGES = ('en', 'ar')

    singleton = models.BooleanField(default=True, unique=True, editable=False)
    year = models.PositiveSmallIntegerField(
        'Report year',
        validators=[MinValueValidator(1900), MaxValueValidator(2100)],
    )
    english_title = models.CharField(
        'English report name',
        max_length=200,
        default='Annual Report',
        help_text='Shown before the year, e.g. "Annual Report" → "Annual Report 2025".',
    )
    english_image = models.ImageField('English report image', upload_to='pr-annual-report/', blank=True)
    english_pdf = models.FileField(
        'English report PDF',
        upload_to='pr-annual-report/',
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])],
    )
    arabic_title = models.CharField(
        'Arabic report name',
        max_length=200,
        default='التقرير السنوي',
        help_text='Shown before the year when the Arabic tab is selected.',
    )
    arabic_image = models.ImageField('Arabic report image', upload_to='pr-annual-report/', blank=True)
    arabic_pdf = models.FileField(
        'Arabic report PDF',
        upload_to='pr-annual-report/',
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])],
    )

    class Meta:
        verbose_name = 'PR annual report section'
        verbose_name_plural = 'PR annual report section'
        constraints = [
            models.CheckConstraint(check=models.Q(singleton=True), name='pr_annual_report_feature_single_row'),
        ]

    def __str__(self):
        return f'{self.english_title} {self.year}'

    def heading(self, language):
        title = self.arabic_title if language == 'ar' else self.english_title
        return f'{title} {self.year}'.strip()

    def image_for(self, language):
        """The stored image for 'en' or 'ar', or None when absent or missing on disk."""
        if language not in self.LANGUAGES:
            return None
        field = self.arabic_image if language == 'ar' else self.english_image
        if not field:
            return None
        try:
            return field if field.storage.exists(field.name) else None
        except Exception:
            return None

    def pdf_for(self, language):
        """The stored PDF for 'en' or 'ar', or None when absent or missing on disk."""
        if language not in self.LANGUAGES:
            return None
        field = self.arabic_pdf if language == 'ar' else self.english_pdf
        if not field:
            return None
        try:
            return field if field.storage.exists(field.name) else None
        except Exception:
            return None


class Banner(Stamp):
    PLACEMENTS = [
        ('homepage', 'Homepage'),
        ('corporate_directory', 'Corporate Directory'),
    ]

    title = models.CharField(max_length=240)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='banners/', blank=True, null=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    placement = models.CharField(
        max_length=32,
        choices=PLACEMENTS,
        default='homepage',
    )
    class Meta: ordering=('order','-created_at')
    def __str__(self): return self.title

class BannerButton(Stamp):
    TYPES=[('url','URL'),('page','Page'),('document','Document'),('image','Image'),('email','Email')]
    banner=models.ForeignKey(Banner,on_delete=models.CASCADE,related_name='buttons'); text=models.CharField(max_length=100); button_type=models.CharField(max_length=20,choices=TYPES,default='url'); is_main=models.BooleanField(default=False); order=models.PositiveIntegerField(default=0); is_active=models.BooleanField(default=True)
    url=models.URLField(max_length=1000,blank=True); page=models.ForeignKey(NavigationPage,on_delete=models.SET_NULL,null=True,blank=True,related_name='banner_buttons'); document=models.FileField(upload_to='banner-documents/',blank=True,null=True); image=models.ImageField(upload_to='banner-images/',blank=True,null=True); email=models.EmailField(blank=True)
    class Meta: ordering=('order','id')
    def clean(self):
        vals={'url':self.url,'page':self.page,'document':self.document,'image':self.image,'email':self.email}
        required={'url':'url','page':'page','document':'document','image':'image','email':'email'}[self.button_type]
        if not vals[required]: raise ValidationError({required:'This field is required for the selected button type.'})
    def save(self,*args,**kwargs):
        super().save(*args,**kwargs)
        if self.is_main: type(self).objects.filter(banner=self.banner,is_main=True).exclude(pk=self.pk).update(is_main=False)
    def target_url(self):
        if self.button_type=='url': return self.url or '#'
        if self.button_type=='page' and self.page_id: return reverse('page_detail',args=[self.page_id])
        if self.button_type=='document' and self.document: return self.document.url
        if self.button_type=='image' and self.image: return self.image.url
        if self.button_type=='email' and self.email: return 'mailto:'+self.email
        return '#'
    def __str__(self): return self.text

class News(Stamp):
    PLACEMENTS = [
        ('homepage', 'Homepage'),
        ('corporate_directory', 'Corporate Directory'),
    ]

    heading = models.CharField(max_length=220)
    paragraph = models.TextField()
    image = models.ImageField(upload_to='news/', blank=True, null=True)
    date = models.DateField()
    link = models.URLField(max_length=1000, blank=True)
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    placement = models.CharField(
        max_length=32,
        choices=PLACEMENTS,
        default='homepage',
    )

    class Meta:
        ordering = ('order', '-date', '-created_at')

    def __str__(self): return self.heading

class ActivityLog(Stamp):
    ACTIONS=[('created','Created'),('updated','Updated'),('deleted','Deleted')]
    user=models.ForeignKey(settings.AUTH_USER_MODEL,null=True,blank=True,on_delete=models.SET_NULL); action=models.CharField(max_length=20,choices=ACTIONS); object_type=models.CharField(max_length=80); object_name=models.CharField(max_length=220)
    class Meta: ordering=('-created_at',)
    def __str__(self): return f'{self.action} {self.object_name}'
