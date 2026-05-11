from django.db import models
import os,uuid,random
from decimal import Decimal
import barcode
from barcode.writer import ImageWriter
from django.core.exceptions import ValidationError
from django.conf import settings
from django.contrib.auth.models import User
# Create your models here.

class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, null=True)
    def __str__(self):
        return self.name

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True)
    def __str__(self):
        return self.user.username

def Custom_location(instance,filename):
    ext = filename.split('.')[-1]
    filename = f"{uuid.uuid4()}.{ext}"
    username = instance.user.username
    return os.path.join('barcodes',username,filename)

class Company(models.Model):
    company_name = models.CharField(max_length=70)
    phone = models.CharField(max_length=15,null=True,blank=True)
    company_address = models.CharField(max_length=150,null=True,blank=True)
    # icon = models.ImageField(upload_to=Custom_location,null=True,blank=True)
    created_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['company_name'],
                name='unique_company'
            )
        ]
    def __str__(self):
        return self.company_name


class Customer(models.Model):
    type = (
        ['Merchant','Merchant'],
        ['SR','SR'],
        ['Retailer','Retailer'],
    )
    customer_type = models.CharField(choices=type,default='Merchant',max_length=10)
    name = models.CharField(max_length=50,null=True)
    phone = models.CharField(max_length=15,null=True)
    address = models.CharField(max_length=15,null=True)
    total_buy_product = models.IntegerField(null=True,blank=True,default=0)
    total_buy_amount = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    total_paid = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True) 
    total_due = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    last_paid_amount = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    last_paid_time = models.DateTimeField(auto_now_add=True,null=True,blank=True)
    last_due_amount = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    last_due_time = models.DateTimeField(auto_now_add=True,null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['name','phone'],
                name='unique_customer' 
            )
        ]
    def __str__(self):
        return self.name

class PaymentHistory(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    total_paid = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True) 
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)

class SrPaymentHistory(models.Model):
    sr = models.ForeignKey(Customer, on_delete=models.SET_NULL,null=True,blank=True)
    total_paid = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True) 
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)

class SrPaymentDetails(models.Model):
    sr_history = models.ForeignKey(SrPaymentHistory, on_delete=models.CASCADE)
    merchant = models.ForeignKey(Customer, on_delete=models.SET_NULL,null=True,blank=True)
    amount = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True) 
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)

class Product(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    code = models.CharField(max_length=50,null=True,blank=True,unique=True)
    barcode_image = models.ImageField(upload_to=Custom_location, null=True, blank=True)
    name = models.CharField(max_length=50)
    quantity = models.PositiveIntegerField(default=0)
    cost_rate = models.DecimalField(max_digits=30,decimal_places=3,default=0)
    dp = models.DecimalField(max_digits=30,decimal_places=2,default=0)
    parcent = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True,default=0)
    sale_rate = models.DecimalField(max_digits=30,decimal_places=2,default=0)
    total_sale_number = models.PositiveBigIntegerField(default=0,null=True,blank=True)
    total_sale_amount = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    description = models.TextField(blank=True,null=True,default="")
    created_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['company','name','code'],
                name='unique_product_per_company' 
            )
        ]
    def __str__(self):
        return f" {self.name} - {self.company}" 
    def clean(self):
        if self.sale_rate <= 0 or self.dp <= 0:
            raise ValidationError("সঠিক তথ্য দিন । ")
        if self.quantity > 0:
            if self.cost_rate <= 0 :
                raise ValidationError("ক্রয়মূল্য অবশ্যয় থাকা লাগবে !")
        if self.sale_rate is not None and self.cost_rate is not None:
            if self.sale_rate < self.cost_rate:
                raise ValidationError("বিক্রয়মূল্য অবশ্যয় ক্রয়মূল্য থেকে বেশি থাকা লাগবে !")
        if self.cost_rate is not None and self.dp is not None:
            if self.dp < self.cost_rate:
                raise ValidationError("ক্রয়মূল্য অবশ্যয় ডিপি থেকে কম থাকা লাগবে !")
    def save(self, *args, **kwargs):
        if not self.code:  # শুধু প্রথমবার save হলে generate হবে
            self.code = self.generate_unique_code()
        super().save(*args, **kwargs)
        if not self.barcode_image:
            # Create directory if not exists
            barcode_dir = os.path.join(settings.MEDIA_ROOT, "barcodes")
            os.makedirs(barcode_dir, exist_ok=True)
            # File path
            name = self.name.replace(" ", "_")
            company = self.company.company_name.replace(" ", "_")
            file_name = f"{name}_{company}_barcode"
            full_path = os.path.join(barcode_dir, file_name)
            # Generate barcode using Code128
            Code128 = barcode.get_barcode_class('code128')
            barcode_obj = Code128(self.code, writer=ImageWriter())
            final_path = barcode_obj.save(full_path)
            # Save into ImageField
            self.barcode_image = f"barcodes/{os.path.basename(final_path)}"
            super().save(update_fields=['barcode_image'])
        if self.quantity > 0 and self.cost_rate > 0:
            discount = Decimal(self.dp) - Decimal(self.cost_rate)
            percent = (discount*100)/self.dp
            self.parcent = Decimal(percent)
            super().save(update_fields=['parcent'])
    def delete(self, *args, **kwargs):
        # delete barcode file if exists
        if self.barcode_image:
            barcode_path = os.path.join(settings.MEDIA_ROOT, self.barcode_image.name)
            if os.path.exists(barcode_path):
                os.remove(barcode_path)
        super().delete(*args, **kwargs)
    @staticmethod
    def generate_unique_code():
        while True:
            unique_code = uuid.uuid4().hex[:13].upper()  # 15 digit number
            if not Product.objects.filter(code=unique_code).exists():
                return unique_code


class Memo(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL,related_name='memos',null=True,blank=True)
    customer_name = models.CharField(max_length=50,null=True,blank=True)
    address = models.CharField(max_length=150,null=True,blank=True,default=' ')
    phone = models.CharField(max_length=15,null=True,blank=True,default=' ')
    total = models.DecimalField(max_digits=30,decimal_places=2,default=0)
    total_with_less = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    cash_pay = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    later_pay = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    total_due = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    total_less = models.DecimalField(max_digits=10,decimal_places=2,default=0,null=True,blank=True)
    date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    def __str__(self):
        return f"Memo #{self.id} - {self.customer.name if self.customer else self.customer_name}"

class MemoItem(models.Model):
    memo = models.ForeignKey(Memo,on_delete=models.CASCADE,related_name="items")
    merchant = models.ForeignKey(Customer, on_delete=models.SET_NULL,null=True,blank=True)
    product = models.ForeignKey(Product,on_delete=models.SET_NULL,null=True)
    quantity = models.PositiveBigIntegerField()
    sub_total = models.DecimalField(max_digits=30,decimal_places=2)
    less = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True,default=0)  
    total_with_less = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    def __str__(self):
        return self.product.name +" " + str(self.quantity) + " পিচ "


class SrReturnProduct(models.Model):
    memo_item = models.ForeignKey(MemoItem, on_delete=models.CASCADE)
    product = models.ForeignKey(Product,on_delete=models.SET_NULL,null=True,blank=True)
    sr = models.ForeignKey(Customer, on_delete=models.SET_NULL,null=True,blank=True,related_name="sr")
    merchant = models.ForeignKey(Customer, on_delete=models.SET_NULL,null=True,blank=True,related_name="merchant")
    quantity = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)


class RetailerMemo(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL,related_name='retailer_memos',null=True,blank=True)
    total = models.DecimalField(max_digits=30,decimal_places=2,default=0)
    total_with_less = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    total_due = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    total_less = models.DecimalField(max_digits=10,decimal_places=2,default=0,null=True,blank=True)
    date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    def __str__(self):
        return f"Memo #{self.id} - {self.customer.name if self.customer else self.customer_name}"

class RetailerProduct(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE) 
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(null=True,blank=True)
    cost_rate = models.DecimalField(max_digits=30,decimal_places=3,null=True,blank=True,default=0)
    sale_rate = models.DecimalField(max_digits=30,decimal_places=2,null=True,blank=True,default=0)
    total_sale_number = models.PositiveBigIntegerField(default=0,null=True,blank=True)
    total_sale_amount = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    def __str__(self):
        return f" {self.product.name}" 
    
class RetailerMemoItem(models.Model):
    memo = models.ForeignKey(RetailerMemo,on_delete=models.CASCADE,related_name="retailer_memo_items")
    product = models.ForeignKey(RetailerProduct,on_delete=models.SET_NULL,null=True)
    quantity = models.PositiveBigIntegerField()
    sub_total = models.DecimalField(max_digits=30,decimal_places=2)
    less = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True,default=0)  
    date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    def __str__(self):
        return self.product.product.name +" " + str(self.quantity) + " পিচ "


class RetailerBuyList (models.Model):
    memo = models.ForeignKey(Memo,on_delete=models.CASCADE,null=True,blank=True)  
    retailer = models.ForeignKey(Customer,on_delete=models.SET_NULL,null=True,blank=True)  
    product = models.ForeignKey(Product,on_delete=models.SET_NULL,null=True,blank=True) 
    quantity = models.PositiveIntegerField(null=True,blank=True)
    sub_total = models.DecimalField(max_digits=30,decimal_places=3,null=True,blank=True,default=0)
    less = models.DecimalField(max_digits=30,decimal_places=3,null=True,blank=True,default=0)
    sub_total_with_less = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True,default=0)
    created_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    def __str__(self):
        return f" {self.product}" 
    

class ProductAddHistory (models.Model):
    product = models.ForeignKey(Product,on_delete=models.CASCADE,null=True,blank=True)  
    company_name = models.CharField(max_length=100,null=True,blank=True)
    product_name = models.CharField(max_length=100,null=True,blank=True)
    quantity = models.PositiveIntegerField(null=True,blank=True)
    cost_rate = models.DecimalField(max_digits=30,decimal_places=3,null=True,blank=True,default=0)
    parcent = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True,default=0)
    created_at = models.DateTimeField(auto_now=True)
    added_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    def __str__(self):
        return f" {self.product}" 
    
class MerchantBuyHistory (models.Model):
    memo = models.ForeignKey(Memo,on_delete=models.CASCADE,null=True,blank=True)  
    merchant = models.ForeignKey(Customer,on_delete=models.SET_NULL,null=True,blank=True)  
    product = models.ForeignKey(Product,on_delete=models.SET_NULL,null=True,blank=True) 
    quantity = models.PositiveIntegerField(null=True,blank=True)
    sub_total = models.DecimalField(max_digits=30,decimal_places=3,null=True,blank=True,default=0)
    less = models.DecimalField(max_digits=30,decimal_places=3,null=True,blank=True,default=0)
    total_with_less = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True,default=0)
    created_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL,null=True,blank=True)
    def __str__(self):
        return f" {self.product}" 

class TransferProduct(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE,related_name='transferproducts',null=True,blank=True)
    total = models.DecimalField(max_digits=30,decimal_places=2,default=0,null=True,blank=True)
    date = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"TransferProduct #{self.id} - {self.customer.name if self.customer else self.customer_name}"

class TransferProductItem(models.Model):
    transferProduct = models.ForeignKey(TransferProduct,on_delete=models.CASCADE,related_name="transferproductitems")
    product = models.ForeignKey(Product,on_delete=models.SET_NULL,null=True)
    price = models.DecimalField(max_digits=30,decimal_places=2,null=True,blank=True)
    transfer_quantity = models.PositiveBigIntegerField()
    date = models.DateTimeField(auto_now_add=True)
    





