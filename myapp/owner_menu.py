from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CategoryForm, DishForm
from .models import Category, MenuItem, Role
from .permissions import restaurant_required

owner_only = restaurant_required(Role.OWNER)


def back(request):
    return redirect('menu', request.restaurant.slug)


@owner_only
def menu(request):
    dishes = MenuItem.objects.filter(restaurant=request.restaurant).select_related('category').order_by('name')
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')
    if query:
        dishes = dishes.filter(name__icontains=query)
    if category.isdigit():
        dishes = dishes.filter(category_id=category)
    return render(request, 'owner/menu.html', {
        'title': 'Menu', 'q': query, 'category': category,
        'page': Paginator(dishes, 12).get_page(request.GET.get('page')),
        'categories': Category.objects.filter(restaurant=request.restaurant).order_by('name')})


def edit(request, model, form_class, pk, title):
    """Add (no pk) or change a record of this restaurant only."""
    record = (get_object_or_404(model, pk=pk, restaurant=request.restaurant) if pk
              else model(restaurant=request.restaurant))
    form = form_class(request.POST or None, request.FILES or None, instance=record)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Saved.')
        return back(request)
    return render(request, 'owner/form.html', {'title': title, 'form': form})


@owner_only
def dish(request, pk=None):
    return edit(request, MenuItem, DishForm, pk, 'Dish')


@owner_only
def category(request, pk=None):
    return edit(request, Category, CategoryForm, pk, 'Category')


def delete(request, model, pk, blocked):
    record = get_object_or_404(model, pk=pk, restaurant=request.restaurant)
    try:
        record.delete()
        messages.success(request, 'Deleted.')
    except ProtectedError:
        messages.error(request, blocked)
    return back(request)


@require_POST
@owner_only
def dish_delete(request, pk):
    return delete(request, MenuItem, pk, 'This dish is in past orders. Mark it sold out instead.')


@require_POST
@owner_only
def category_delete(request, pk):
    return delete(request, Category, pk, 'Move or delete its dishes first.')


@require_POST
@owner_only
def dish_toggle(request, pk):
    item = get_object_or_404(MenuItem, pk=pk, restaurant=request.restaurant)
    item.is_available = not item.is_available
    item.save(update_fields=['is_available'])
    return back(request)