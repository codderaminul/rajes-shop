from author.models import Company,Product,Customer,Memo,MemoItem,TransferProductItem,SrPaymentDetails,SrReturnProduct,RetailerMemoItem
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from decimal import Decimal, InvalidOperation
from django.forms import modelformset_factory
from django.forms import BaseModelFormSet

class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ['company_name','phone','company_address',]
    def __init__(self,*args, **kwargs):
        super(CompanyForm,self).__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({
                'class': 'form-control',
                'placeholder': f'Enter {field.label}'
            })
        # if self.instance and self.instance.pk:  
        #     self.fields['company_name'].disabled = True
    def clean(self):
        cleaned_data = super().clean()
        company_name = cleaned_data.get("company_name")
        # form এ instance থাকলে সেটা বাদ দিতে হবে (update case এর জন্য)
        qs = Company.objects.filter(company_name=company_name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)

        if qs.exists():
            raise forms.ValidationError("⚠️ এই কোম্পানিটি আগে থেকেই আছে।")

        return cleaned_data


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['company','name','cost_rate','quantity','dp','sale_rate','description']
    def __init__(self,*args, **kwargs):
        super(ProductForm,self).__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({
                'class': 'form-control',
                'placeholder': f'Enter {field.label}'
            })

        if self.instance and self.instance.pk:   # 👉 Update Mode
            self.fields['company'].disabled = True
            self.fields['cost_rate'].disabled = True
            self.fields['quantity'].disabled = True
            self.fields['dp'].disabled = True

    def clean(self):
        cleaned_data = super().clean()
        company = cleaned_data.get("company")
        name = cleaned_data.get("name")

        # form এ instance থাকলে সেটা বাদ দিতে হবে (update case এর জন্য)
        qs = Product.objects.filter(company=company, name=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("⚠️ এই পণ্যটি আগে থেকেই আছে।")
        return cleaned_data
    
    


class MemoForm(forms.ModelForm):
    class Meta:
        model = Memo
        fields = ["customer_name","address"]
        widgets = {
            "customer_name": forms.TextInput(attrs={"class": "form-control "}),
            "address": forms.TextInput(attrs={"class": "form-control "}),
        }

class RegularMemoForm(forms.ModelForm):
    class Meta:
        model = Memo
        fields = ["customer"]
        widgets = {
            "customer": forms.Select(attrs={"id": "customer", "style": "display:none;"})
        }
    def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.fields["customer"].required = True


class SrPaymentForm(forms.ModelForm):
    merchant = forms.ModelChoiceField(
        queryset=Customer.objects.filter(customer_type="Merchant"),
        required=False,
        widget=forms.Select(attrs={"class": "form-control merchant-select"})
    )
    amount = forms.DecimalField(
        max_digits=30,
        decimal_places=2,
        required=True,
        widget=forms.NumberInput(attrs={
            "class": "form-control pay-amount",
            "placeholder": "Enter payment amount",
            "min": "0"
        })
    )
    class Meta:
        model = SrPaymentDetails
        fields = ["merchant", "amount"]   # 👈 এখানে amount যুক্ত করলাম
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["merchant"].queryset = Customer.objects.filter(customer_type="Merchant")
class BaseSrPaymentFormSet(BaseModelFormSet):
    def clean(self):
        super().clean()
        for form in self.forms:
            if self.can_delete and self._should_delete_form(form):
                continue
SrPaymentFormSet = modelformset_factory(SrPaymentDetails, form=SrPaymentForm, formset=BaseSrPaymentFormSet, extra=1,can_delete=True)


class SrReturnProductForm(forms.ModelForm):
    class Meta:
        model = SrReturnProduct
        fields = ["merchant", "product","quantity"]   # 👈 এখানে amount যুক্ত করলাম
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["merchant"].queryset = Customer.objects.filter(customer_type="Merchant")
        self.fields["merchant"].required = True
        self.fields["product"].required = True
        self.fields["quantity"].required = True
class BaseSrReturnProductFormSet(BaseModelFormSet):
    def clean(self):
        super().clean()
        for form in self.forms:
            if self.can_delete and self._should_delete_form(form):
                continue
SrReturnProductFormSet = modelformset_factory(SrReturnProduct, form=SrReturnProductForm, formset=BaseSrReturnProductFormSet, extra=1,can_delete=True)


class MemoItemForm(forms.ModelForm):
    merchant = forms.ModelChoiceField(
        queryset=Customer.objects.filter(customer_type="Merchant"),
        required=False,
        widget=forms.Select(attrs={"class": "form-control merchant-select"})
    )
    class Meta:
        model = MemoItem
        fields = ["product", "quantity", "sub_total","less"]   
        widgets = {
            "product": forms.Select(attrs={"class":"form-control product-select"}),
            "quantity": forms.NumberInput(attrs={"class":"form-control quantity-input"}),
            "sub_total": forms.NumberInput(attrs={"class":"form-control price-input"}),
            "less": forms.NumberInput(attrs={"class":"form-control less-input"}),
        }
    def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.fields["product"].queryset = Product.objects.all()
            self.fields["merchant"].queryset = Customer.objects.filter(customer_type="Merchant")
            # formset-এর prefix অনুযায়ী class বানানো
            prefix = kwargs.get("prefix", None)
            if prefix:
                self.fields["product"].widget.attrs.update({
                    "class": f"form-control product-select {prefix}-product"
                })

class BaseMemoItemFormSet(BaseModelFormSet):
    def clean(self):
        super().clean()
        has_items = False
        for form in self.forms:
            if self.can_delete and self._should_delete_form(form):
                continue
            product = form.cleaned_data.get("product")
            quantity = form.cleaned_data.get("quantity")
            if product and quantity:
                has_items = True
                break
        if not has_items:
            raise forms.ValidationError("কমপক্ষে একটি পণ্য দিতে হবে।")
MemoItemFormSet = modelformset_factory(MemoItem, form=MemoItemForm, formset=BaseMemoItemFormSet, extra=1,can_delete=True)

class RetailerMemoItemForm(forms.ModelForm):
    class Meta:
        model = RetailerMemoItem
        fields = ["product", "quantity", "sub_total","less"]   
        widgets = {
            "product": forms.Select(attrs={"class":"form-control product-select"}),
            "quantity": forms.NumberInput(attrs={"class":"form-control quantity-input"}),
            "sub_total": forms.NumberInput(attrs={"class":"form-control price-input"}),
            "less": forms.NumberInput(attrs={"class":"form-control less-input"}),
        }
    def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            # formset-এর prefix অনুযায়ী class বানানো
            prefix = kwargs.get("prefix", None)
            if prefix:
                self.fields["product"].widget.attrs.update({
                    "class": f"form-control product-select {prefix}-product"
                })
class RetailerBaseMemoItemFormSet(BaseModelFormSet):
    def clean(self):
        super().clean()
        has_items = False
        for form in self.forms:
            if self.can_delete and self._should_delete_form(form):
                continue
            product = form.cleaned_data.get("product")
            quantity = form.cleaned_data.get("quantity")
            if product and quantity:
                has_items = True
                break
        if not has_items:
            raise forms.ValidationError("কমপক্ষে একটি পণ্য দিতে হবে।")
RetailerMemoItemFormSet = modelformset_factory(RetailerMemoItem, form=RetailerMemoItemForm, formset=RetailerBaseMemoItemFormSet, extra=1,can_delete=True)


class TransferProductItemForm(forms.ModelForm):
    class Meta:
        model = TransferProductItem
        fields = ["product", "transfer_quantity"]   
        widgets = {
            "product": forms.Select(attrs={"class":"form-control product-select"}),
            "transfer_quantity": forms.NumberInput(attrs={"class":"form-control quantity-input"}),
        }
    def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.fields["product"].queryset = Product.objects.all()
            # formset-এর prefix অনুযায়ী class বানানো
            prefix = kwargs.get("prefix", None)
            if prefix:
                self.fields["product"].widget.attrs.update({
                    "class": f"form-control product-select {prefix}-product"
                })
class BaseTransferProductItemFormSet(BaseModelFormSet):
    def clean(self):
        super().clean()
        has_items = False
        for form in self.forms:
            if self.can_delete and self._should_delete_form(form):
                continue
            product = form.cleaned_data.get("product")
            transfer_quantity = form.cleaned_data.get("transfer_quantity")
            if product and transfer_quantity:
                has_items = True
                break
        if not has_items:
            raise forms.ValidationError("কমপক্ষে একটি পণ্য দিতে হবে।")
TransferProductItemFormSet = modelformset_factory(TransferProductItem, form=TransferProductItemForm, formset=BaseTransferProductItemFormSet, extra=1,can_delete=True)


class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ["customer_type","name","phone","address"]
    def __init__(self,*args, **kwargs):
        super(CustomerForm,self).__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({
                'class': 'form-control',
                'placeholder': f'Enter {field.label}'
            })


class LoginForm(forms.Form):
    username = forms.CharField(max_length=100,widget=forms.TextInput(attrs={
        'class':'form-control', 
        'id':'login-username',
        'placeholder':'Enter Username',
        'autocomplete': 'off'
        
        }))
    password = forms.CharField(max_length=50,widget=forms.PasswordInput(attrs={
        'class':'form-control', 
        'id':'login-password',
        'placeholder':'Enter Password',
        'autocomplete': 'new-password',
        'onfocus': "this.removeAttribute('readonly');"
        }))











