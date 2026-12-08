from django.contrib import messages

from django import forms

from django.contrib.auth import authenticate, login, logout

from django.contrib.auth.decorators import login_required

from django.db.models import Count, Prefetch, Q

from django.http import FileResponse, Http404, HttpResponseRedirect
import mimetypes
from types import SimpleNamespace

from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from django.views.decorators.http import require_POST

from .models import *

from .forms import *

from .utils import log, crumbs
from django.contrib.auth import update_session_auth_hash

# =========================================================
# FRONTEND
# =========================================================

class MailtoRedirect(HttpResponseRedirect):
    # Django only allows http/https/ftp redirects by default.
    allowed_schemes = ['mailto']


def home(request):

    banners = Banner.objects.filter(
        is_active=True,
        placement='homepage',
    ).prefetch_related(
        'buttons'
    ).order_by(
        'order',
        '-created_at'
    )

    news = News.objects.filter(
        is_active=True,
        placement='homepage',
    )[:7]

    pages = NavigationPage.objects.prefetch_related(
        'documents',
        'links',
        'images',
        'emails'
    )

    return render(
        request,
        'frontend/home.html',
        {
            'banners': banners,
            'news': news,
            'pages': pages
        }
    )


def navbar_detail(request, pk):

    navbar = get_object_or_404(
        Navbar.objects.prefetch_related(
            'items__children__children__children__children',
            'items__page__documents',
            'items__page__links',
            'items__page__images',
            'items__page__emails',
            'items__navigation_document',
            'items__navigation_link',
            'items__navigation_image',
            'items__navigation_email'
        ),
        pk=pk,
        is_active=True
    )

    return render(
        request,
        'frontend/navigation_section.html',
        {
            'navbar': navbar
        }
    )


def pr_reports(request):
    """Public Relations reports archive (PDF design page 8).

    /section/<PR pk>/ is the Public Relations landing page; its "Reports"
    item links here. The protected download and cover URLs are unchanged.
    """
    navbar = get_object_or_404(Navbar, name='PR', is_active=True)

    categories = list(
        PRDocumentCategory.objects.filter(
            is_active=True,
        ).order_by(
            'order',
            'name',
        )
    )
    documents = list(
        PRDocument.objects.filter(
            category__is_active=True,
            is_published=True,
        ).select_related(
            'category',
        ).order_by(
            'order',
            '-publication_year',
            'title',
        )
    )

    years = [document.publication_year for document in documents]
    first_year = min([2010, *years])
    last_year = max([timezone.localdate().year, *years])
    first_range = (first_year // 5) * 5
    last_range = (last_year // 5) * 5
    year_ranges = [
        {'start': year, 'end': year + 4}
        for year in range(first_range, last_range + 1, 5)
    ]
    selected_document = documents[0] if documents else None

    return render(
        request,
        'frontend/public_relations.html',
        {
            'navbar': navbar,
            'categories': categories,
            'documents': documents,
            'year_ranges': year_ranges,
            'selected_document': selected_document,
            # The shared header marks a section active when
            # item.navbar_id matches it; this keeps "Public Relations"
            # highlighted without changing the header template.
            'item': SimpleNamespace(navbar_id=navbar.pk),
        }
    )


def _pr_resource_is_public(document):
    return (
        document.is_published
        and document.category.is_active
    )


def _serve_pr_file(file_field, *, as_attachment):
    if not file_field:
        raise Http404
    content_type = mimetypes.guess_type(file_field.name)[0]
    return FileResponse(
        file_field.open('rb'),
        as_attachment=as_attachment,
        filename=file_field.name.rsplit('/', 1)[-1],
        content_type=content_type or 'application/octet-stream',
    )


def pr_document_download(request, pk):
    document = get_object_or_404(
        PRDocument.objects.select_related('category'),
        pk=pk,
    )
    if not _pr_resource_is_public(document):
        if not request.user.is_authenticated:
            raise Http404
    if document.external_url:
        return redirect(document.external_url)
    return _serve_pr_file(document.document_file, as_attachment=True)


def pr_document_cover(request, pk):
    document = get_object_or_404(
        PRDocument.objects.select_related('category'),
        pk=pk,
    )
    if not _pr_resource_is_public(document) and not request.user.is_authenticated:
        raise Http404
    return _serve_pr_file(document.cover_image, as_attachment=False)


def pr_protected_media(request, kind, storage_name):
    if kind == 'documents':
        stored_name = f'pr-documents/{storage_name}'
        document = PRDocument.objects.filter(
            document_file=stored_name,
        ).select_related('category').first()
        if document:
            if not _pr_resource_is_public(document):
                if not request.user.is_authenticated:
                    raise Http404
            return _serve_pr_file(document.document_file, as_attachment=True)
    elif kind == 'covers':
        stored_name = f'pr-covers/{storage_name}'
        document = PRDocument.objects.filter(
            cover_image=stored_name,
        ).select_related('category').first()
        if document:
            if not _pr_resource_is_public(document) and not request.user.is_authenticated:
                raise Http404
            return _serve_pr_file(document.cover_image, as_attachment=False)
    raise Http404


def page_detail(request, pk):

    page = get_object_or_404(
        NavigationPage.objects.select_related(
            'navigation_item__navbar',
            'navigation_item__navigation_document',
        ).prefetch_related(
            'documents',
            'links',
            'images',
            'emails'
        ),
        pk=pk
    )

    if (
        page.navigation_item.name == 'Corporate Directory'
        and page.navigation_item.navbar.name == 'Arab Invest'
    ):
        return render(
            request,
            'frontend/corporate_directory.html',
            {
                'page': page,
                'breadcrumbs': crumbs(page.navigation_item),
                'employees': DirectoryEmployee.objects.filter(
                    is_active=True
                ),
                'directory_document': getattr(
                    page.navigation_item,
                    'navigation_document',
                    None,
                ),
                'directory_banners': Banner.objects.filter(
                    is_active=True,
                    placement='corporate_directory',
                ).prefetch_related('buttons'),
                'directory_news': News.objects.filter(
                    is_active=True,
                    placement='corporate_directory',
                ),
            }
        )

    if (
        page.navigation_item.name == 'Organization Structure'
        and page.navigation_item.navbar.name == 'Arab Invest'
    ):
        structure = OrganizationStructure.objects.filter(
            is_active=True
        ).order_by(
            'order',
            'pk',
        ).first()
        departments = Department.objects.none()
        if structure:
            departments = Department.objects.filter(
                structure=structure,
                is_active=True,
            ).prefetch_related(
                Prefetch(
                    'subdepartments',
                    queryset=Subdepartment.objects.filter(
                        is_active=True
                    ).order_by(
                        'order',
                        'name',
                    ),
                    to_attr='active_subdepartments',
                )
            ).order_by(
                'order',
                'name',
            )

        return render(
            request,
            'frontend/organization_structure.html',
            {
                'page': page,
                'organization_structure': structure,
                'departments': departments,
                'organization_document': getattr(
                    page.navigation_item,
                    'navigation_document',
                    None,
                ),
            }
        )

    return render(
        request,
        'frontend/page.html',
        {
            'page': page,
            'breadcrumbs': crumbs(page.navigation_item)
        }
    )


def navigation_detail(request, pk):

    item = get_object_or_404(
        NavigationItem.objects.select_related(
            'navbar',
            'parent'
        ).prefetch_related(
            'children'
        ),
        pk=pk,
        is_active=True
    )

    if item.item_type == 'page' and hasattr(item, 'page'):
        return redirect(
            'page_detail',
            item.page.pk
        )

    if item.item_type == 'document' and hasattr(
        item,
        'navigation_document'
    ):
        return redirect(
            item.navigation_document.document.url
        )

    if item.item_type == 'link' and hasattr(
        item,
        'navigation_link'
    ):
        return redirect(
            item.navigation_link.url
        )

    if item.item_type == 'image' and hasattr(
        item,
        'navigation_image'
    ):
        return redirect(
            item.navigation_image.image.url
        )

    if item.item_type == 'email' and hasattr(
        item,
        'navigation_email'
    ):
        return MailtoRedirect(
            item.navigation_email.mailto_url
        )

    return render(
        request,
        'frontend/navigation_detail.html',
        {
            'item': item,
            'children': item.children.filter(
                is_active=True
            ),
            'breadcrumbs': crumbs(item)
        }
    )


# =========================================================
# AUTHENTICATION
# =========================================================

def login_view(request):

    if request.user.is_authenticated:
        return redirect('dashboard')

    error = None

    if request.method == 'POST':

        u = authenticate(
            request,
            username=request.POST.get(
                'username',
                ''
            ),
            password=request.POST.get(
                'password',
                ''
            )
        )

        if u:
            login(request, u)

            return redirect(
                request.GET.get('next') or 'dashboard'
            )

        error = 'Invalid username or password.'

    return render(
        request,
        'registration/login.html',
        {
            'error': error
        }
    )


def logout_view(request):

    logout(request)

    return redirect('home')


# =========================================================
# DASHBOARD
# =========================================================

@login_required
def dashboard(request):

    pages = NavigationPage.objects.prefetch_related(
        'documents',
        'links',
        'images'
    )

    health = {
        'active_navigation':
            NavigationItem.objects.filter(
                is_active=True
            ).count(),

        'published_banners':
            Banner.objects.filter(
                is_active=True
            ).count(),

        'pages_without_images':
            pages.filter(
                image=''
            ).count(),

        'pages_without_resources':
            sum(
                1
                for p in pages
                if not (
                    p.documents.exists()
                    or p.links.exists()
                    or p.images.exists()
                )
            ),

        'banners_without_buttons':
            Banner.objects.annotate(
                n=Count('buttons')
            ).filter(
                n=0
            ).count(),

        'inactive_navigation':
            NavigationItem.objects.filter(
                is_active=False
            ).count()
    }

    counts = {
        'navbars':
            Navbar.objects.count(),

        'navigation':
            NavigationItem.objects.count(),

        'pages':
            NavigationPage.objects.count(),

        'documents':
            PageDocument.objects.count()
            + NavigationDocument.objects.count(),

        'links':
            PageLink.objects.count()
            + NavigationLink.objects.count(),

        'images':
            PageImage.objects.count()
            + NavigationImage.objects.count(),

        'banners':
            Banner.objects.count(),

        'news':
            News.objects.count()
    }

    return render(
        request,
        'dashboard/index.html',
        {
            'counts': counts,
            'health': health,
            'activities':
                ActivityLog.objects.select_related(
                    'user'
                )[:10]
        }
    )


@login_required
def corporate_directory_management(request):
    directory_page = NavigationPage.objects.filter(
        navigation_item__name='Corporate Directory',
        navigation_item__navbar__name='Arab Invest',
    ).select_related(
        'navigation_item'
    ).first()

    return render(
        request,
        'dashboard/corporate_directory.html',
        {
            'directory_page': directory_page,
            'employee_count': DirectoryEmployee.objects.count(),
            'banner_count': Banner.objects.filter(
                placement='corporate_directory'
            ).count(),
            'news_count': News.objects.filter(
                placement='corporate_directory'
            ).count(),
        }
    )


@login_required
def organization_structure_management(request):
    structure = OrganizationStructure.objects.order_by(
        'order',
        'pk',
    ).first()
    if structure is None:
        raise Http404('Organization structure has not been initialized.')

    departments = Department.objects.filter(
        structure=structure
    )

    return render(
        request,
        'dashboard/organization_structure.html',
        {
            'structure': structure,
            'department_count': departments.count(),
            'subdepartment_count': Subdepartment.objects.filter(
                department__structure=structure
            ).count(),
        }
    )


@login_required
def organization_structure_edit(request):
    structure = OrganizationStructure.objects.order_by(
        'order',
        'pk',
    ).first()
    if structure is None:
        raise Http404('Organization structure has not been initialized.')

    return crud(
        request,
        OrganizationStructureForm,
        OrganizationStructure,
        'dashboard/form.html',
        'Edit CEO Heading',
        'organization_structure_management',
        structure.pk,
    )


@login_required
def public_relations_management(request):
    return render(
        request,
        'dashboard/public_relations.html',
        {
            'category_count': PRDocumentCategory.objects.count(),
            'document_count': PRDocument.objects.count(),
            'published_document_count': PRDocument.objects.filter(
                is_published=True,
                category__is_active=True,
            ).count(),
        }
    )


@login_required
def search(request):

    q = request.GET.get(
        'q',
        ''
    ).strip()

    results = []

    if q:

        for x in NavigationItem.objects.filter(
            name__icontains=q
        )[:10]:

            results.append(
                (
                    'Navigation',
                    x.name,
                    x.get_absolute_url()
                )
            )

        for x in NavigationPage.objects.filter(
            heading__icontains=q
        )[:10]:

            results.append(
                (
                    'Page',
                    x.heading,
                    f'/page/{x.pk}/'
                )
            )

        for x in News.objects.filter(
            heading__icontains=q
        )[:10]:

            results.append(
                (
                    'News',
                    x.heading,
                    x.link or '#'
                )
            )

        for x in PageDocument.objects.filter(
            name__icontains=q
        )[:10]:

            results.append(
                (
                    'Document',
                    x.name,
                    x.document.url
                )
            )

        for x in NavigationDocument.objects.filter(
            name__icontains=q
        )[:10]:

            results.append(
                (
                    'Document',
                    x.name,
                    x.document.url
                )
            )

    return render(
        request,
        'dashboard/search.html',
        {
            'q': q,
            'results': results
        }
    )


# =========================================================
# GENERIC CRUD HELPERS
# =========================================================

def crud(
    request,
    form_class,
    model,
    template,
    title,
    redirect_name,
    pk=None,
    initial=None
):

    obj = (
        get_object_or_404(
            model,
            pk=pk
        )
        if pk
        else None
    )

    if request.method == "POST":

        form = form_class(
            request.POST,
            request.FILES,
            instance=obj
        )

        if form.is_valid():

            saved = form.save()

            log(
                request,
                "updated" if obj else "created",
                saved
            )

            messages.success(
                request,
                f"{title} saved successfully."
            )

            return redirect(
                redirect_name
            )

        else:

            print(
                "================================"
            )

            print(
                "FORM IS INVALID"
            )

            print(
                form.errors
            )

            print(
                "================================"
            )

    else:

        form = form_class(
            instance=obj,
            initial=initial
        )

    return render(
        request,
        template,
        {
            "form": form,
            "title": title,
            "object": obj
        }
    )


def delete_obj(
    request,
    model,
    pk,
    redirect_name
):

    if request.method != 'POST':
        return redirect(
            redirect_name
        )

    obj = get_object_or_404(
        model,
        pk=pk
    )

    name = str(obj)

    typ = model.__name__

    obj.delete()

    if request.user.is_authenticated:

        ActivityLog.objects.create(
            user=request.user,
            action='deleted',
            object_type=typ,
            object_name=name
        )

    messages.success(
        request,
        f'{typ} deleted successfully.'
    )

    return redirect(
        redirect_name
    )


# =========================================================
# NAVBARS
# =========================================================

@login_required
def navbars(request):

    return render(
        request,
        'dashboard/list.html',
        {
            'title': 'Top Navigation',
            'description':
                'Main header navigation items.',
            'items':
                Navbar.objects.all(),
            'columns':
                [
                    'Name',
                    'URL',
                    'Order',
                    'Status'
                ],
            'kind': 'navbar',
            'add_name': 'navbar_add',
            'edit_name': 'navbar_edit',
            'delete_name': 'navbar_delete'
        }
    )


@login_required
def navbar_add(request):

    return crud(
        request,
        NavbarForm,
        Navbar,
        'dashboard/form.html',
        'Create Navbar',
        'navbars'
    )


@login_required
def navbar_edit(request, pk):

    return crud(
        request,
        NavbarForm,
        Navbar,
        'dashboard/form.html',
        'Edit Navbar',
        'navbars',
        pk
    )


@login_required
@require_POST
def navbar_delete(request, pk):

    return delete_obj(
        request,
        Navbar,
        pk,
        'navbars'
    )


# =========================================================
# NAVIGATION
# =========================================================

@login_required
def navigation_list(request):

    navbars = Navbar.objects.prefetch_related(
        'items__children__children__children__children',
        'items__page',
        'items__navigation_document',
        'items__navigation_link',
        'items__navigation_image',
        'items__navigation_email'
    )

    q = request.GET.get(
        'q',
        ''
    ).strip()

    if q:

        navbars = Navbar.objects.filter(
            Q(name__icontains=q)
            | Q(items__name__icontains=q)
        ).distinct().prefetch_related(
            'items__children__children__children__children'
        )

    return render(
        request,
        'dashboard/navigation.html',
        {
            'navbars': navbars,
            'q': q
        }
    )


@login_required
def navigation_add(
    request,
    parent_pk=None
):

    parent = None

    if parent_pk:

        parent = get_object_or_404(
            NavigationItem,
            pk=parent_pk
        )

    if request.method == "POST":

        form = NavigationItemForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            item = form.save(
                commit=False
            )

            if parent:

                item.parent = parent
                item.navbar = parent.navbar

            item.save()

            messages.success(
                request,
                "Navigation item created successfully."
            )

            return redirect(
                "navigation_list"
            )

        else:

            print(
                "FORM ERRORS:",
                form.errors
            )

    else:

        initial = {}

        if parent:

            initial = {
                "navbar": parent.navbar_id,
                "parent": parent.pk,
            }

        form = NavigationItemForm(
            initial=initial
        )

    return render(
        request,
        "dashboard/form.html",
        {
            "form": form,
            "title": "Create Navigation Item",
            "object": None,
        }
    )


@login_required
def navigation_edit(
    request,
    pk
):

    return crud(
        request,
        NavigationItemForm,
        NavigationItem,
        'dashboard/form.html',
        'Edit Navigation Item',
        'navigation_list',
        pk
    )


@login_required
@require_POST
def navigation_delete(
    request,
    pk
):

    return delete_obj(
        request,
        NavigationItem,
        pk,
        'navigation_list'
    )


# =========================================================
# PAGES
# =========================================================

@login_required
def page_list(request):

    return render(
        request,
        'dashboard/list.html',
        {
            'title': 'Pages',
            'description':
                'Corporate pages connected to navigation.',
            'items':
                NavigationPage.objects.select_related(
                    'navigation_item__navbar'
                ).all(),
            'kind': 'page',
            'add_name': 'page_add',
            'edit_name': 'page_edit',
            'delete_name': 'page_delete'
        }
    )


@login_required
def page_add(request):

    return crud(
        request,
        NavigationPageForm,
        NavigationPage,
        'dashboard/form.html',
        'Create Page',
        'page_list'
    )


@login_required
def page_edit(request, pk):

    return crud(
        request,
        NavigationPageForm,
        NavigationPage,
        'dashboard/form.html',
        'Edit Page',
        'page_list',
        pk
    )


@login_required
@require_POST
def page_delete(request, pk):

    return delete_obj(
        request,
        NavigationPage,
        pk,
        'page_list'
    )


# =========================================================
# RESOURCE MAP
# =========================================================

RESOURCE_MAP = {
    'directory_employees': (
        DirectoryEmployee,
        DirectoryEmployeeForm,
        'Directory Employees',
        'Add Directory Employee',
        'directory_employee_add',
        'directory_employee_edit',
        'directory_employee_delete'
    ),

    'organization_departments': (
        Department,
        DepartmentForm,
        'Organization Departments',
        'Add Department',
        'organization_department_add',
        'organization_department_edit',
        'organization_department_delete'
    ),

    'organization_subdepartments': (
        Subdepartment,
        SubdepartmentForm,
        'Organization Subdepartments',
        'Add Subdepartment',
        'organization_subdepartment_add',
        'organization_subdepartment_edit',
        'organization_subdepartment_delete'
    ),

    'pr_document_categories': (
        PRDocumentCategory,
        PRDocumentCategoryForm,
        'PR Document Categories',
        'Add PR Category',
        'pr_document_category_add',
        'pr_document_category_edit',
        'pr_document_category_delete'
    ),

    'pr_documents': (
        PRDocument,
        PRDocumentForm,
        'PR Documents',
        'Add PR Document',
        'pr_document_add',
        'pr_document_edit',
        'pr_document_delete'
    ),

    'page_documents': (
        PageDocument,
        PageDocumentForm,
        'Page Documents',
        'Upload Page Document',
        'page_document_add',
        'page_document_edit',
        'page_document_delete'
    ),

    'page_links': (
        PageLink,
        PageLinkForm,
        'Page Links',
        'Create Page Link',
        'page_link_add',
        'page_link_edit',
        'page_link_delete'
    ),

    'page_images': (
        PageImage,
        PageImageForm,
        'Page Images',
        'Upload Page Image',
        'page_image_add',
        'page_image_edit',
        'page_image_delete'
    ),

    'navigation_documents': (
        NavigationDocument,
        NavigationDocumentForm,
        'Navigation Documents',
        'Upload Navigation Document',
        'navigation_document_add',
        'navigation_document_edit',
        'navigation_document_delete'
    ),

    'navigation_links': (
        NavigationLink,
        NavigationLinkForm,
        'Navigation Links',
        'Create Navigation Link',
        'navigation_link_add',
        'navigation_link_edit',
        'navigation_link_delete'
    ),

    'navigation_images': (
        NavigationImage,
        NavigationImageForm,
        'Navigation Images',
        'Upload Navigation Image',
        'navigation_image_add',
        'navigation_image_edit',
        'navigation_image_delete'
    ),
    'page_emails': (
        PageEmail,
        PageEmailForm,
        'Page Emails',
        'Add Page Email',
        'page_email_add',
        'page_email_edit',
        'page_email_delete'
    ),

    'navigation_emails': (
        NavigationEmail,
        NavigationEmailForm,
        'Navigation Emails',
        'Add Navigation Email',
        'navigation_email_add',
        'navigation_email_edit',
        'navigation_email_delete'
    ),
}


# =========================================================
# RESOURCES
# =========================================================

@login_required
def resource_list(request, key):

    model, form, title, _, _, _, _ = RESOURCE_MAP[key]
    kinds = {
        'directory_employees': 'directory_employee',
        'organization_departments': 'organization_department',
        'organization_subdepartments': 'organization_subdepartment',
        'pr_document_categories': 'pr_document_category',
        'pr_documents': 'pr_document',
    }
    kind = kinds.get(key, 'resource')
    items = model.objects.all()
    if key == 'organization_departments':
        structure = OrganizationStructure.objects.order_by(
            'order',
            'pk',
        ).first()
        items = items.filter(structure=structure) if structure else items.none()
    elif key == 'organization_subdepartments':
        structure = OrganizationStructure.objects.order_by(
            'order',
            'pk',
        ).first()
        items = (
            items.filter(department__structure=structure)
            if structure
            else items.none()
        )
        items = items.select_related('department__structure')
    elif key == 'pr_documents':
        items = items.select_related('category')

    return render(
        request,
        'dashboard/list.html',
        {
            'title': title,
            'description':
                (
                    'Manage employee names, extensions and display order.'
                    if key == 'directory_employees'
                    else 'Manage department names, order and publication status.'
                    if key == 'organization_departments'
                    else 'Manage subdepartments and their parent departments.'
                    if key == 'organization_subdepartments'
                    else 'Manage PR categories and their display order.'
                    if key == 'pr_document_categories'
                    else 'Manage report metadata, covers, PDF files, external URLs and publication status.'
                    if key == 'pr_documents'
                    else 'Database-managed resources.'
                ),
            'items': items,
            'kind': kind,
            'resource_key': key,
            'add_name':
                key + '_add',
            'edit_name':
                key + '_edit',
            'delete_name':
                key + '_delete'
        }
    )


@login_required
def resource_add(request, key):

    model, form, _, title, add, edit, delete = RESOURCE_MAP[key]

    return crud(
        request,
        form,
        model,
        'dashboard/form.html',
        title,
        key + '_list'
    )


@login_required
def resource_edit(request, key, pk):

    model, form, _, title, add, edit, delete = RESOURCE_MAP[key]

    return crud(
        request,
        form,
        model,
        'dashboard/form.html',
        'Edit ' + model.__name__,
        key + '_list',
        pk
    )


@login_required
def resource_delete(request, key, pk):

    if key == 'pr_document_categories' and request.method == 'POST':
        category = get_object_or_404(PRDocumentCategory, pk=pk)
        if category.documents.exists():
            messages.error(
                request,
                'This category still contains documents. Move or delete them before deleting the category.',
            )
            return redirect(key + '_list')

    return delete_obj(
        request,
        RESOURCE_MAP[key][0],
        pk,
        key + '_list'
    )


# =========================================================
# BANNERS
# =========================================================

@login_required
def banner_list(request):
    placement = request.GET.get('placement')
    banners = Banner.objects.annotate(
        button_count=Count('buttons')
    )
    if placement in dict(Banner.PLACEMENTS):
        banners = banners.filter(placement=placement)

    return render(
        request,
        'dashboard/list.html',
        {
            'title': (
                'Communication Banners'
                if placement == 'corporate_directory'
                else 'Banners'
            ),
            'description':
                (
                    'Banners displayed below the Corporate Directory.'
                    if placement == 'corporate_directory'
                    else 'Homepage hero content and carousel slides.'
                ),
            'items': banners,
            'kind': 'banner',
            'add_name': 'banner_add',
            'edit_name': 'banner_edit',
            'delete_name': 'banner_delete'
        }
    )


@login_required
def banner_add(request):
    placement = request.GET.get('placement')
    initial = (
        {'placement': placement}
        if placement in dict(Banner.PLACEMENTS)
        else None
    )

    return crud(
        request,
        BannerForm,
        Banner,
        'dashboard/form.html',
        'Create Banner',
        'banner_list',
        initial=initial
    )


@login_required
def banner_edit(request, pk):

    return crud(
        request,
        BannerForm,
        Banner,
        'dashboard/form.html',
        'Edit Banner',
        'banner_list',
        pk
    )


@login_required
@require_POST
def banner_delete(request, pk):

    return delete_obj(
        request,
        Banner,
        pk,
        'banner_list'
    )


# =========================================================
# BANNER BUTTONS
# =========================================================

@login_required
def banner_buttons(request, banner_pk):

    b = get_object_or_404(
        Banner,
        pk=banner_pk
    )

    return render(
        request,
        'dashboard/buttons.html',
        {
            'banner': b,
            'items': b.buttons.all()
        }
    )


@login_required
def banner_button_add(
    request,
    banner_pk
):

    b = get_object_or_404(
        Banner,
        pk=banner_pk
    )

    if request.method == 'POST':

        form = BannerButtonForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            obj = form.save(
                commit=False
            )

            obj.banner = b
            obj.save()

            log(
                request,
                'created',
                obj
            )

            messages.success(
                request,
                'Banner button saved.'
            )

            return redirect(
                'banner_buttons',
                banner_pk=b.pk
            )

    else:

        form = BannerButtonForm(
            initial={
                'banner': b.pk
            }
        )

    form.fields['banner'].widget = (
        forms.HiddenInput()
        if False
        else form.fields['banner'].widget
    )

    return render(
        request,
        'dashboard/form.html',
        {
            'form': form,
            'title': 'Add Banner Button'
        }
    )


@login_required
def banner_button_edit(
    request,
    pk
):

    obj = get_object_or_404(
        BannerButton,
        pk=pk
    )

    if request.method == 'POST':

        form = BannerButtonForm(
            request.POST,
            request.FILES,
            instance=obj
        )

        if form.is_valid():

            obj = form.save()

            log(
                request,
                'updated',
                obj
            )

            messages.success(
                request,
                'Banner button updated.'
            )

            return redirect(
                'banner_buttons',
                banner_pk=obj.banner_id
            )

    else:

        form = BannerButtonForm(
            instance=obj
        )

    return render(
        request,
        'dashboard/form.html',
        {
            'form': form,
            'title': 'Edit Banner Button'
        }
    )


@login_required
@require_POST
def banner_button_delete(
    request,
    pk
):

    obj = get_object_or_404(
        BannerButton,
        pk=pk
    )

    b = obj.banner
    name = str(obj)

    obj.delete()

    ActivityLog.objects.create(
        user=request.user,
        action='deleted',
        object_type='BannerButton',
        object_name=name
    )

    messages.success(
        request,
        'Banner button deleted.'
    )

    return redirect(
        'banner_buttons',
        banner_pk=b.pk
    )


@login_required
@require_POST
def banner_button_main(
    request,
    pk
):

    obj = get_object_or_404(
        BannerButton,
        pk=pk
    )

    BannerButton.objects.filter(
        banner=obj.banner
    ).update(
        is_main=False
    )

    obj.is_main = True
    obj.save()

    messages.success(
        request,
        'Main button updated.'
    )

    return redirect(
        'banner_buttons',
        banner_pk=obj.banner_id
    )


@login_required
def banner_preview(
    request,
    pk
):

    return render(
        request,
        'frontend/banner_preview.html',
        {
            'banner':
                get_object_or_404(
                    Banner.objects.prefetch_related(
                        'buttons'
                    ),
                    pk=pk
                )
        }
    )


# =========================================================
# NEWS
# =========================================================

@login_required
def news_list(request):
    placement = request.GET.get('placement')
    news = News.objects.all()
    if placement in dict(News.PLACEMENTS):
        news = news.filter(placement=placement)

    return render(
        request,
        'dashboard/list.html',
        {
            'title': (
                'Corporate Directory News'
                if placement == 'corporate_directory'
                else 'News & Updates'
            ),
            'description':
                (
                    'Published news displayed below the Corporate Directory.'
                    if placement == 'corporate_directory'
                    else 'Editorial updates shown on the homepage.'
                ),
            'items': news,
            'kind': 'news',
            'add_name': 'news_add',
            'edit_name': 'news_edit',
            'delete_name': 'news_delete'
        }
    )


@login_required
def news_add(request):
    placement = request.GET.get('placement')
    initial = (
        {'placement': placement}
        if placement in dict(News.PLACEMENTS)
        else None
    )

    return crud(
        request,
        NewsForm,
        News,
        'dashboard/form.html',
        'Create News',
        'news_list',
        initial=initial
    )


@login_required
def news_edit(request, pk):

    return crud(
        request,
        NewsForm,
        News,
        'dashboard/form.html',
        'Edit News',
        'news_list',
        pk
    )


@login_required
@require_POST
def news_delete(request, pk):

    return delete_obj(
        request,
        News,
        pk,
        'news_list'
    )


# =========================================================
# PROFILE & SETTINGS
# =========================================================

@login_required
def profile(request):

    if request.method == "POST":

        username = request.POST.get(
            "username",
            ""
        ).strip()

        current_password = request.POST.get(
            "current_password",
            ""
        )

        new_password = request.POST.get(
            "new_password",
            ""
        )

        confirm_password = request.POST.get(
            "confirm_password",
            ""
        )


        # Check username

        if not username:

            messages.error(
                request,
                "Username cannot be empty."
            )

            return redirect("profile")


        # Check current password

        if not request.user.check_password(
            current_password
        ):

            messages.error(
                request,
                "Current password is incorrect."
            )

            return redirect("profile")


        # Check password confirmation

        if new_password != confirm_password:

            messages.error(
                request,
                "New passwords do not match."
            )

            return redirect("profile")


        # Check new password

        if not new_password:

            messages.error(
                request,
                "New password cannot be empty."
            )

            return redirect("profile")


        # Update existing Django User

        request.user.username = username

        request.user.set_password(
            new_password
        )

        request.user.save(
            update_fields=[
                "username",
                "password",
            ]
        )


        # Keep current administrator logged in

        update_session_auth_hash(
            request,
            request.user
        )


        messages.success(
            request,
            "Username and password updated successfully."
        )

        return redirect("profile")


    return render(
        request,
        "dashboard/profile.html"
    )

@login_required
def settings_page(request):

    return render(
        request,
        'dashboard/settings.html'
    )