from django import forms

from .models import Category, MenuItem


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']

    def clean_name(self):
        name = self.cleaned_data['name']
        same = Category.objects.filter(restaurant=self.instance.restaurant, name__iexact=name)
        if same.exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('This category already exists.')
        return name


class DishForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = ['category', 'name', 'description', 'price', 'photo', 'station',
                  'is_vegetarian', 'is_popular', 'is_new', 'is_available']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # only this restaurant's categories can be chosen
        choices = Category.objects.filter(restaurant=self.instance.restaurant)
        self.fields['category'].queryset = choices.order_by('name')
        self.fields['category'].label_from_instance = lambda c: c.name

    def clean_price(self):
        price = self.cleaned_data['price']
        if price <= 0:
            raise forms.ValidationError('Price must be more than 0.')
        return price