"""Public Relations archive: category slug/description, report description and Arabic PDF.

Additive only. Existing categories get a slug built from their name before the
column is made unique; no existing row or file is removed.
"""
import django.core.validators
from django.db import migrations, models
from django.utils.text import slugify


def fill_category_slugs(apps, schema_editor):
    Category = apps.get_model('core', 'PRDocumentCategory')
    used = set()
    for category in Category.objects.order_by('pk'):
        base = slugify(category.name)[:110] or 'category'
        slug, n = base, 2
        while slug in used:
            slug, n = f'{base}-{n}', n + 1
        used.add(slug)
        Category.objects.filter(pk=category.pk).update(slug=slug)


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0008_navigation_email_page_email'),
    ]

    operations = [
        migrations.AddField(
            model_name='prdocumentcategory',
            name='slug',
            field=models.SlugField(max_length=120, null=True, blank=True),
        ),
        migrations.RunPython(fill_category_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='prdocumentcategory',
            name='slug',
            field=models.SlugField(
                max_length=120,
                unique=True,
                help_text='Used in the page address, e.g. annual-reports. Leave blank to create it from the name.',
            ),
        ),
        migrations.AddField(
            model_name='prdocumentcategory',
            name='description',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='prdocument',
            name='description',
            field=models.TextField(blank=True),
        ),
        migrations.AlterField(
            model_name='prdocument',
            name='document_file',
            field=models.FileField(
                blank=True,
                upload_to='pr-documents/',
                validators=[django.core.validators.FileExtensionValidator(allowed_extensions=['pdf'])],
                verbose_name='English PDF',
            ),
        ),
        migrations.AddField(
            model_name='prdocument',
            name='arabic_document_file',
            field=models.FileField(
                blank=True,
                upload_to='pr-documents/',
                validators=[django.core.validators.FileExtensionValidator(allowed_extensions=['pdf'])],
                verbose_name='Arabic PDF',
            ),
        ),
    ]
