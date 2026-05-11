from django.shortcuts import render,redirect,get_object_or_404
from author.forms import SrReturnProductFormSet,LoginForm,CompanyForm,ProductForm,CustomerForm,MemoItemFormSet,MemoForm,RegularMemoForm,SrPaymentFormSet,RetailerMemoItemFormSet
from author.models import SrReturnProduct,RetailerBuyList,SrPaymentHistory,SrPaymentDetails,PaymentHistory,Company,Product,Customer,MemoItem,Memo,ProductAddHistory,RetailerMemoItem,RetailerMemo,RetailerProduct,MerchantBuyHistory
from django.http import JsonResponse
import json
from decimal import Decimal
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth import authenticate, login as auth_login ,logout
from django.contrib import messages

from django.utils import timezone
from datetime import timedelta, timezone as dt_timezone,datetime
from django.core.paginator import Paginator
from django.db.models import Sum, F,DecimalField,Q,ExpressionWrapper
from django.conf import settings
from django.contrib.auth.decorators import user_passes_test
import subprocess
from django.http import HttpResponse
from django.core.exceptions import ValidationError


# Create your views here.
def role_required(allowed_roles=[]):
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            try:
                user_role = request.user.userprofile.role.name
            except:
                messages.error(request, "Role not assigned")
                return redirect('author:home')
            if user_role not in allowed_roles:
                messages.error(request, "আপনার এই পেজে প্রবেশের অনুমতি নেই")
                return redirect('author:home')

            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator

superuser_required = user_passes_test(
    lambda u: u.is_active,
    login_url='author:user-login'
)
def UserLogin(request):
    if request.method == 'POST':
        try:
            form = LoginForm(request.POST)
            if form.is_valid():
                username = form.cleaned_data.get('username')
                password = form.cleaned_data.get('password')
                user = authenticate(request,username=username,password=password)
                if user is not None and user.is_active:
                    auth_login(request,user)
                    messages.success(request,"আপনি প্রবেশ করেছেন !")
                    return redirect('author:home')
                else:
                    messages.error(request,"আপনার ইউজার নাম বা পাসওয়ার্ড ভুল আছে !")
                    # return redirect('author:login')
        except Exception as e:
            messages.error(request,e)
    else:
        form = LoginForm()
    return render(request, 'author/login.html',{'form':form})  

def UserLogOut(request):
    logout(request)
    messages.success(request,"আপনি বের হয়ে গেছেন !")
    return redirect('author:user-login')



@superuser_required
def daily_review(request):
    date_str = request.GET.get("date")
    if date_str:
        selected_date = timezone.datetime.strptime(date_str, "%Y-%m-%d").date()
        today = datetime.combine(selected_date, datetime.min.time())
        tomorrow = datetime.combine(selected_date + timedelta(days=1), datetime.min.time())
    else:
        today = datetime.now().date()
        tomorrow = today + timedelta(days=1)
    try:
        sales_data = (
            MemoItem.objects.filter(date__gte=today,date__lt=tomorrow)
            .values('product__id', 'product__name','product__company__company_name')
            .annotate(
            total_quantity=Sum('quantity'),
            total_sale_amount=Sum('sub_total')-Sum('less'),
            total_cost=Sum(F('quantity') * F('product__cost_rate'), output_field=DecimalField()),
            )
            .annotate(
                profit=F('total_sale_amount') - F('total_cost')
            )
            .order_by('product__name')
            )
        
        totals = (
            MemoItem.objects.filter(date__gte=today,date__lt=tomorrow)
            .aggregate(
                total_product=Sum('quantity'),
                total_sale=Sum('sub_total')-Sum('less'),
                total_cost=Sum(F('quantity') * F('product__cost_rate'), output_field=DecimalField()),

            )
        )
        totals['total_profit'] = totals['total_sale'] - totals['total_cost']

        context = {
            "sales_data": sales_data,
            "totals": totals,
            "date":today,
        }
    except:
        sales_data = 0
        totals = 0
        context = {
            "sales_data": sales_data,
            "totals": totals,
            "date":today,
        }
    return render(request,"author/author_dashboard.html",context)

BANGLA_MONTHS = {
            1: "জানুয়ারি",
            2: "ফেব্রুয়ারি",
            3: "মার্চ",
            4: "এপ্রিল",
            5: "মে",
            6: "জুন",
            7: "জুলাই",
            8: "আগস্ট",
            9: "সেপ্টেম্বর",
            10: "অক্টোবর",
            11: "নভেম্বর",
            12: "ডিসেম্বর",
        }

@superuser_required
def monthly_review(request):
    try:
        month_str = request.GET.get("month")
        if month_str:
            year, month = map(int, month_str.split("-"))
        else:
            today = timezone.localdate()  
            month = today.month
            year = today.year
        month_name = BANGLA_MONTHS.get(month, "")
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year+1, 1, 1)
        else:
            end_date = datetime(year, month+1, 1)

        sales_data = (
            MemoItem.objects.filter(date__gte=start_date, date__lt=end_date)
            .values('product__id', 'product__name','product__company__company_name')
            .annotate(
            total_quantity=Sum('quantity'),
            total_sale_amount=Sum('sub_total')-Sum('less'),
            total_cost=Sum(F('quantity') * F('product__cost_rate'), output_field=DecimalField()),
            )
            .annotate(
                profit=F('total_sale_amount') - F('total_cost')
            )
            .order_by('product__name')
            )
        
        totals = (
            MemoItem.objects.filter(date__gte=start_date, date__lt=end_date)
            .aggregate(
                total_product=Sum('quantity'),
                total_sale=Sum('sub_total')-Sum('less'),
                total_cost=Sum(F('quantity') * F('product__cost_rate'), output_field=DecimalField()),

            )
        )
        totals['total_profit'] = totals['total_sale'] - totals['total_cost']

        context = {
            "sales_data": sales_data,
            "totals": totals,
            "date":month_name,
        }
    except:
        sales_data = 0
        totals = 0
        context = {
            "sales_data": sales_data,
            "totals": totals,
            "date":month_name,
        }
    return render(request,"author/monthly_review.html",context)

@superuser_required
def yearly_review(request):
    try:
        date_str = request.GET.get("year")
        if date_str:
            year = int(date_str)
        else:
            year = timezone.now().year
        sales_data = (
            MemoItem.objects.filter(date__year=year)
            .values('product__id', 'product__name','product__company__company_name')
            .annotate(
            total_quantity=Sum('quantity'),
            total_sale_amount=Sum('sub_total')-Sum('less'),
            total_cost=Sum(F('quantity') * F('product__cost_rate'), output_field=DecimalField()),
            )
            .annotate(
                profit=F('total_sale_amount') - F('total_cost')
            )
            .order_by('product__name')
            )
        
        totals = (
            MemoItem.objects.filter(date__year=year)
            .aggregate(
                total_product=Sum('quantity'),
                total_sale=Sum('sub_total')-Sum('less'),
                total_cost=Sum(F('quantity') * F('product__cost_rate'), output_field=DecimalField()),

            )
        )
        totals['total_profit'] = totals['total_sale'] - totals['total_cost']

        context = {
            "sales_data": sales_data,
            "totals": totals,
            "date":year,
        }
    except:
        sales_data = 0
        totals = 0
        context = {
            "sales_data": sales_data,
            "totals": totals,
            "date":year,
        }
    return render(request,"author/yearly_review.html",context)




# Product Information
@superuser_required
def current_product_sell_list(request,id,date):
    day = timezone.datetime.strptime(date, "%Y-%m-%d").date()
    today = datetime.combine(day, datetime.min.time())
    tomorrow = datetime.combine(day + timedelta(days=1), datetime.min.time())
    product = Product.objects.get(id=id)
    memo_items = MemoItem.objects.filter(product=product,date__gte=today,date__lt=tomorrow).order_by("-date")
    page_number = request.GET.get('page', 1)        
    paginator = Paginator(memo_items, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request,"author/product_details.html",{"product":product,"page_obj":page_obj})   
    
@superuser_required
@role_required(['Admin','Author'])
def add_product(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        try:
            product = form.save(commit=False)   # 🔑 এখানেই magic
            product.created_by = request.user
            product.save()
            change_history = ProductAddHistory.objects.get(
                product=product,
                company_name=product.company,
                product_name=product.name,
            )
            if change_history:
                change_history.parcent = product.parcent
                change_history.cost_rate = product.cost_rate
                change_history.added_by = request.user
                change_history.save()
            else:
                ProductAddHistory.objects.create(
                    product=product,
                    company_name=product.company,
                    product_name=product.name,
                    quantity=product.quantity,
                    parcent = product.parcent,
                    cost_rate = product.cost_rate,
                    added_by = request.user
                )
            messages.success(request,'পণ্যটি সংরক্ষণ করা হল ।')
        except Exception as e:
            messages.error(request,e)
        return redirect('author:product-list')
    else:
        form = ProductForm()
        return render(request,"author/add_product.html",{'form':form})

@superuser_required
def retailer_product_list(request,id):
    customer = Customer.objects.get(id=id)
    products = (
        RetailerProduct.objects
        .filter(customer=customer)
    )
    if request.method == 'POST':
        try:
            query = request.POST.get("search").strip()
        except:
            query = request.GET.get("search").strip()
        try:
            if query:
                products = products.filter(
                    Q(product__code__icontains=query) | 
                    Q(product__name__icontains=query) | 
                    Q(product__company__company_name__icontains=query) |
                    Q(quantity__icontains=query) |
                    Q(cost_rate__icontains=query) |
                    Q(sale_rate__icontains=query) 
                )
        except Exception as e:
            messages.error(request,e)

    page_number = request.GET.get('page', 1)        # current page
    paginator = Paginator(products, 100)            # প্রতি page এ 100 products
    page_obj = paginator.get_page(page_number)
    return render(request,"author/retailer_product_list.html",{"page_obj":page_obj,"customer":customer})

@superuser_required
def add_product_list(request):    
    query = 0
    products = Product.objects.all().order_by("-created_at")
    if request.method == 'POST':
        try:
            query = request.POST.get("search").strip()
        except:
            query = request.GET.get("search").strip()
        try:
            if query:
                products = products.filter(
                    Q(code__icontains=query) | 
                    Q(name__icontains=query) | 
                    Q(company__company_name__icontains=query) |
                    Q(quantity__icontains=query) |
                    Q(sale_rate__icontains=query) 
                )
        except Exception as e:
            messages.error(request,e)
    page_number = request.GET.get('page', 1)        
    paginator = Paginator(products, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request,"author/add_product_list.html",{'page_obj':page_obj})


@superuser_required
def return_product(request,pk):
    memo = Memo.objects.get(pk=pk)
    memoItems = MemoItem.objects.filter(memo=memo)
    if request.method == 'POST':
        formset = SrReturnProductFormSet(request.POST,queryset=SrReturnProduct.objects.none())
        if formset.is_valid():
            for item_form in formset:
                item_data = item_form.cleaned_data
                if item_data and not item_data.get('DELETE', False):
                    merchant = item_data['merchant']
                    product = item_data['product']
                    quantity = item_data['quantity']
                    try:
                        items = memoItems.filter(product=product,merchant=merchant).first()
                        if 0<quantity<= items.quantity:
                            sub_total_rate =  items.sub_total / items.quantity
                            less_rate =  items.less / items.quantity
                            sale_rate =  items.total_with_less / items.quantity
                            items.sub_total-= (sub_total_rate*quantity)
                            items.less-= (less_rate*quantity)
                            items.total_with_less-= (sale_rate*quantity)
                            items.quantity -= quantity
                            items.save()

                            product = Product.objects.get(id=items.product.id)
                            product.quantity += quantity
                            product.total_sale_number -= quantity
                            product.total_sale_amount -= (quantity*sale_rate)
                            product.save()

                            merchant = Customer.objects.get(id=merchant.id)
                            merchant.total_buy_product -= quantity
                            merchant.total_buy_amount -= (quantity*sale_rate)
                            merchant.total_due -= (quantity*sale_rate)
                            merchant.save()

                            memo.total -= (sub_total_rate*quantity)
                            memo.total_less -= (less_rate*quantity)
                            memo.total_with_less -= (quantity*sale_rate)
                            memo.customer.total_buy_product -= quantity
                            memo.customer.total_buy_amount -= (quantity*sale_rate)
                            memo.customer.total_due -= (quantity*sale_rate)
                            memo.customer.save()
                            memo.save()
                    except Exception as e :
                        messages.error(request, e)
                        return redirect('author:sell-information')
        messages.success(request, 'সফল হয়েছেন ! ')
        return redirect('author:sell-information')
    else:
        formset = SrReturnProductFormSet(queryset=SrReturnProduct.objects.none())
        merchants = Customer.objects.filter(
            memoitem__memo = memo
        ).distinct()
        products = Product.objects.filter(
            memoitem__memo = memo
        ).distinct()
        return render(request,"author/sr_return_product.html",{'customer':memo.customer,'memoItems':memoItems,'merchants':merchants,'products':products,'formset':formset})

@superuser_required
@role_required(['Admin'])
def update_product(request,pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        form = ProductForm(request.POST, instance=product) 
        try:
            form.save()
            messages.success(request, "পণ্যটি পরিবর্তন করা হল!")
            return redirect("author:product-list")
        except Exception as e:
            messages.error(request, e)
    else:
        form = ProductForm(instance=product)
    return render(request,"author/add_product.html",{'form':form})

@superuser_required
@role_required(['Admin'])
def delete_product(request,pk):
    product = get_object_or_404(Product,pk=pk)
    product.delete()
    messages.success(request, "পণ্যটি মুছে ফেলা হল!")
    return redirect("author:product-list")

@superuser_required
@role_required(['Admin','Author'])
def add_more_product(request,pk):
    product = get_object_or_404(Product,pk=pk)
    if request.method == "POST":
        qty = int(request.POST.get("quantity", 0))
        if request.POST.get("discount", 0):
            discount = float(request.POST.get("discount", 0))
        else:
            discount = 0

        less = (discount*float(product.dp))/100
        cost = (float(product.dp) - less)*qty

        before_cost = float(product.cost_rate)*product.quantity
    
        current_cost_rate = (cost+before_cost) / (product.quantity+qty)
        
        product.quantity += qty
        # if product.parcent >0:
        product.parcent = ((float(product.dp) - current_cost_rate)*100)/float(product.dp)
        # else:
        #     product.parcent = discount
        product.cost_rate=current_cost_rate
        product.save()

        ProductAddHistory.objects.create(
            product=product,
            company_name=product.company,
            product_name=product.name,
            quantity=qty,
            parcent = discount,
            cost_rate = current_cost_rate,
            added_by = request.user
        )
    messages.success(request, "নতুন পণ্য যোগ করা হল!")
    return redirect("author:add-product-list")

@superuser_required
@csrf_exempt
def get_product_price(request):
    data = json.loads(request.body)
    product_id =  data.get('product_id','')
    product = Product.objects.get(id=product_id) 
    return JsonResponse({"saleRate":product.sale_rate})


@superuser_required
def product_list(request):
    products = Product.objects.all().order_by("-created_at")
    page_number = request.GET.get('page', 1)        
    paginator = Paginator(products, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request,"author/product_list.html",{'page_obj':page_obj})

@superuser_required
def view_product_list(request):
    products = Product.objects.all().order_by("-created_at")
    page_number = request.GET.get('page', 1)        # current page
    paginator = Paginator(products, 100)            # প্রতি page এ 100 products
    page_obj = paginator.get_page(page_number)
    return render(request,"author/view_product_list.html",{"page_obj":page_obj})

@superuser_required
def product_search(request):
    query = 0
    products = Product.objects.all().order_by("-created_at")
    try:
        query = request.POST.get("search").strip()
    except:
        query = request.GET.get("search").strip()
    try:
        if query:
            products = products.filter(
                Q(code__icontains=query) | 
                Q(name__icontains=query) | 
                Q(company__company_name__icontains=query) |
                Q(quantity__icontains=query) |
                Q(sale_rate__icontains=query) 
            )
    except Exception as e:
        messages.error(request,e)
    page_number = request.GET.get("page", 1)
    paginator = Paginator(products, 100) 
    page_obj = paginator.get_page(page_number)
    return render(request,"author/view_product_list.html",{"page_obj":page_obj,'query':query})

@superuser_required
def product_details(request,id):
    product = Product.objects.get(id=id)
    memo_items = MemoItem.objects.filter(product=product).annotate(
            sale_amount=ExpressionWrapper(
                F('sub_total'),
                output_field=DecimalField(max_digits=10, decimal_places=2)
            )
        ).order_by("-date")
    page_number = request.GET.get('page', 1)        # current page
    paginator = Paginator(memo_items, 100)            # প্রতি page এ 100 products
    page_obj = paginator.get_page(page_number)
    return render(request,"author/product_details.html",{"product":product,"page_obj":page_obj}) 

@superuser_required
def buy_product_details(request,id):
    product = Product.objects.get(id=id)
    history = ProductAddHistory.objects.filter(product=product).order_by("-created_at")
    page_number = request.GET.get('page', 1)        # current page
    paginator = Paginator(history, 100)            # প্রতি page এ 100 products
    page_obj = paginator.get_page(page_number)
    return render(request,"author/product_buy_history.html",{"product":product,"page_obj":page_obj}) 
    

@superuser_required
def product_search_by_author(request):
    products = Product.objects.all()
    query = 0
    try:
        query = request.POST.get("search").strip()
    except:
        query = request.GET.get("search").strip()
    try:
        if query:
            products = products.filter(
                Q(code__icontains=query) | 
                Q(name__icontains=query) | 
                Q(company__company_name__icontains=query) |
                Q(quantity__icontains=query) |
                Q(sale_rate__icontains=query) 
            )
    except Exception as e:
        messages.error(request,e)
    page_number = request.GET.get("page", 1)
    paginator = Paginator(products, 100) 
    page_obj = paginator.get_page(page_number)
    return render(request,"author/product_list.html",{'page_obj':page_obj,'query':query})

# Product End



# Company Information
@superuser_required
def view_company_list(request):
    companies = Company.objects.all().order_by("-created_at")
    page_number = request.GET.get('page', 1)        
    paginator = Paginator(companies, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request,"author/view_company_list.html",{"page_obj":page_obj})


@superuser_required
def company_list(request):
    companies = Company.objects.all().order_by("-created_at")
    page_number = request.GET.get('page', 1)        
    paginator = Paginator(companies, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request,"author/company_list.html",{'page_obj':page_obj})


@superuser_required
@role_required(['Admin','Author'])
def add_company(request):
    if request.method == 'POST':
        form = CompanyForm(request.POST)
        if form.is_valid():
            company = form.save(commit=False)
            company.created_by = request.user
            form.save()
            messages.success(request, "নতুন কোম্পানি সংরক্ষণ হয়েছে!")
            return redirect("author:company-list")
        else:
            messages.error(request, "এই নামে কোম্পানি আগে থেকেই আছে!")
            return redirect("author:add-company")
    else:
        companyForm = CompanyForm()
        return render(request,"author/add_company.html",{'form':companyForm})

@superuser_required
@role_required(['Admin'])
def update_company(request,pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == "POST":
        form = CompanyForm(request.POST, instance=company)
        if form.is_valid():
            form.save()
            messages.success(request, "তথ্য পরিবর্তন হয়েছে !")
            return redirect("author:company-list")
        else:
            messages.error(request, "এই নামে কোম্পানি আগে থেকেই আছে!")
    else:
        form = CompanyForm(instance=company)
    return render(request,"author/add_company.html",{'form':form})

@superuser_required
def company_search(request):
    companies = Company.objects.all()
    query = 0
    try:
        query = request.POST.get("search").strip()
    except:
        query = request.GET.get("search").strip()
    if query:
        companies = companies.filter(
        Q(company_name__icontains=query) |
        Q(phone__icontains=query) |
        Q(company_address__icontains=query))

    page_number = request.GET.get('page', 1)        
    paginator = Paginator(companies, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request,"author/view_company_list.html",{"page_obj":page_obj,'query':query})
    

@superuser_required
def author_company_search(request):
    companies = Company.objects.all()
    query = 0
    try:
        query = request.POST.get("search").strip()
    except:
        query = request.GET.get("search").strip()
    if query:
        companies = companies.filter(
        Q(company_name__icontains=query) |
        Q(phone__icontains=query) |
        Q(company_address__icontains=query))
    page_number = request.GET.get('page', 1)        
    paginator = Paginator(companies, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request,"author/company_list.html",{'page_obj':page_obj,'query':query})


@superuser_required
def company_products(request,id):
    products = Product.objects.filter(company__id=id)
    page_number = request.GET.get('page', 1)       
    paginator = Paginator(products, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request,"author/view_product_list.html",{"page_obj":page_obj}) 
# Company End


# Memo Information
@superuser_required
def barcode_memo(request):
    cart = request.session.get("cart", {})
    print_time = timezone.now()
    # Barcode add
    if request.method == 'POST' and "add_code" in request.POST:
        code = request.POST.get("code").strip()
        try:
            product = Product.objects.get(code=code)
        except Product.DoesNotExist:
            messages.error(request, "Invalid Barcode!")
            return redirect("author:barcode-memo")
        # stock check
        if code in cart:
            if cart[code]["qty"] >= product.quantity:
                messages.error(request, "স্টোক ফুরিয়ে গেছে !")
                return redirect("author:barcode-memo")
            cart[code]["qty"] += 1
            cart[code]["sub_total"] = cart[code]["sale_rate"] * cart[code]["qty"]
            cart[code]["final"] = cart[code]["sub_total"] - cart[code]["less"]
        else:
            if product.quantity <= 0:
                messages.error(request, "স্টোক ফুরিয়ে গেছে !")
                return redirect("author:barcode-memo")
            cart[code] = {
                "code": code,
                "name": product.name,
                "company": product.company.company_name,
                "cost_rate": float(product.cost_rate),
                "sale_rate": float(product.sale_rate),
                "qty": 1,
                "sub_total": float(product.sale_rate),
                "less": 0,
                "final": float(product.sale_rate),
            }
        request.session["cart"] = cart
        return redirect("author:barcode-memo")
    # CANCEL SALE → session clear
    if request.method == "POST" and "cancel_sale" in request.POST:
        request.session["cart"] = {}
        messages.warning(request, "Sale cancelled!")
        return redirect("author:barcode-memo")
    # CONFIRM SALE → Memo create + session clear + enable print
    show_print = False
    if request.method == "POST" and "confirm_sale" in request.POST:
        codes = request.POST.getlist("codes[]")
        memo = Memo.objects.create(total=0)
        subTotal = Decimal("0")
        lessTotal = Decimal("0")
        grand_total = Decimal("0")
        for code in codes:
            product = Product.objects.get(code=code)
            qty = int(request.session["cart"][code]["qty"])
            sub_total = Decimal(request.POST.get(f"sub_total_{code}", 0))
            less = Decimal(request.POST.get(f"less_{code}", 0))
            final = sub_total - less
            MemoItem.objects.create(
                memo=memo,
                product=product,
                quantity=qty,
                sub_total=sub_total,
                less=less,
                total_with_less=sub_total-less,
                created_by=request.user
            )

            # Stock update
            product.quantity -= qty
            product.total_sale_number += qty
            product.total_sale_amount += final
            product.save()

            subTotal += sub_total
            lessTotal += less
            grand_total += final

        memo.total = subTotal
        memo.total_less = lessTotal
        memo.total_with_less = grand_total
        memo.created_by=request.user
        memo.save()

        request.session["cart"] = {}
        messages.success(request, "Sale Confirmed!")
        memos = MemoItem.objects.filter(memo=memo)
        show_print = True
        return render(
            request,
            "author/barcode_memo.html",
            {"cart": {}, "memos": memos, "show_print": show_print,"total":0,'print_time':print_time}
        )
    total = sum(item["final"] for item in cart.values())
    return render(
        request,
        "author/barcode_memo.html",
        {"cart": cart, "show_print": False,"total":total,'print_time':print_time}
    )

@superuser_required
def sale_product_from_retailer(request,id):  
    if request.method == "POST":
        customer = Customer.objects.get(id=id)
        formset = RetailerMemoItemFormSet(request.POST,queryset=RetailerMemoItem.objects.none())
        saved_product=[]
        if formset.is_valid():
            memo = RetailerMemo.objects.create(
                customer = customer,
                total = 0
            )
            for item_form in formset:
                item_data = item_form.cleaned_data
                if item_data and not item_data.get('DELETE', False):
                    product = item_data['product']
                    quantity = item_data['quantity']
                    sub_total = item_data['sub_total']
                    less = item_data['less']
                    less = (sub_total*less)/100
                    # Save MemoItem
                    if product.id in saved_product:
                        # messages.error(request, "একই পণ্যকে ২ বার নেওয়া যাবে না । ")
                        continue
                    else:
                        saved_product.append(product.id)
                    RetailerMemoItem.objects.create(
                        memo=memo,
                        product=product,
                        quantity=quantity,
                        sub_total=sub_total,
                        less = less
                    )
                    # Update memo totals
                    memo.total += sub_total
                    memo.total_less += less
                    memo.total_with_less += (sub_total-less)
                    product = Product.objects.get(id=product.product.id)
                    retailerProduct = RetailerProduct.objects.get(customer=customer,product=product)
                    retailerProduct.quantity -= quantity
                    retailerProduct.total_sale_number += quantity
                    retailerProduct.total_sale_amount += (sub_total-less)
                    retailerProduct.save()
            customer.save()
            memo.created_by=request.user
            memo.save()
            messages.success(request, "ক্রয়ে সফল হয়েছেন")
            return redirect(request.path)
        else:
            print(formset.errors)
            messages.error(request, "সঠিক তথ্য দিন")
            return redirect(request.path)
    else:
        customer = Customer.objects.get(id=id)
        formset = RetailerMemoItemFormSet(queryset=RetailerMemoItem.objects.none())
        products = RetailerProduct.objects.filter(customer=customer)
        return render(request, "author/sale_product_from_retailer.html", {
            "formset": formset,
            "products": products,
            "customer":customer
        })

# Memo Start
@superuser_required
def retailer_memo(request):
    if request.method == "POST":
        form = RegularMemoForm(request.POST)
        formset = MemoItemFormSet(request.POST,queryset=MemoItem.objects.none())
        saved_product=[]
        if form.is_valid() and formset.is_valid():
            current_memo = form.save(commit=False)
            current_memo.customer = form.cleaned_data.get("customer")
            current_memo.total = 0
            current_memo.created_by=request.user
            current_memo.save()
            update_customer = Customer.objects.get(id=form.cleaned_data.get("customer").id)
            for item_form in formset:
                item_data = item_form.cleaned_data
                if item_data and not item_data.get('DELETE', False):
                    product = item_data['product']
                    quantity = item_data['quantity']
                    sub_total = item_data['sub_total']
                    less = item_data['less']
                    less = (sub_total*less)/100
                    # Save MemoItem
                    if product.id in saved_product:
                        # messages.error(request, "একই পণ্যকে ২ বার নেওয়া যাবে না । ")
                        continue
                    else:
                        saved_product.append(product.id)
                    MemoItem.objects.create(
                        memo=current_memo,
                        product=product, 
                        quantity=quantity,
                        sub_total=sub_total,
                        less=less,
                        total_with_less=sub_total-less,
                        created_by=request.user
                    )
                    try:
                        retailerproduct = RetailerProduct.objects.get(product=product,customer=update_customer)
                        pre_cost = retailerproduct.cost_rate*retailerproduct.quantity
                        cost_rate = (pre_cost+sub_total-less) / (retailerproduct.quantity+quantity)
                        retailerproduct.quantity += quantity
                        retailerproduct.cost_rate = cost_rate
                        retailerproduct.save()
                    except:
                        cost_rate = (sub_total-less) / quantity
                        RetailerProduct.objects.create(product=product,customer=update_customer,quantity=quantity,cost_rate=cost_rate,created_by=request.user)
                    RetailerBuyList.objects.create(
                        memo = current_memo,
                        retailer = current_memo.customer,
                        product = product,
                        quantity = quantity,
                        sub_total=sub_total,
                        less=less,
                        sub_total_with_less = sub_total - less,
                        created_by = request.user
                    )
                    # Update product stock & sales
                    product.quantity -= quantity
                    product.total_sale_number += quantity
                    product.total_sale_amount += sub_total-less
                    product.save()
                    # Update memo totals
                    current_memo.total += sub_total
                    current_memo.total_less += less
                    current_memo.total_with_less += (sub_total - less) 
                    current_memo.total_due += (sub_total - less) 
                    update_customer.total_buy_product += quantity 
            update_customer.total_buy_amount += current_memo.total_with_less 
            update_customer.total_due += current_memo.total_with_less 
            # current_memo.total_due = ((current_memo.total - current_memo.total_less)) - form.cleaned_data.get("cash_amount")
            update_customer.save()
            current_memo.save()
          
            messages.success(request, "ক্রয়ে সফল হয়েছেন")
            return redirect('author:sell-information')
        else:
            print(formset.errors)
            messages.error(request, "সঠিক তথ্য দিন")
            return redirect('author:retailer-memo')
    else:
        form = RegularMemoForm()
        formset = MemoItemFormSet(queryset=MemoItem.objects.none())
        products = Product.objects.all().order_by("-created_at")
        retailers = Customer.objects.filter(customer_type="Retailer").order_by("-created_at")
        return render(request, "author/retailer_memo.html", {   
            "form": form,
            "formset": formset,
            "products": products,
            "retailers": retailers,
        })



@superuser_required
def regular_buyer_memo(request):
    if request.method == "POST":
        form = RegularMemoForm(request.POST)
        formset = MemoItemFormSet(request.POST,queryset=MemoItem.objects.none())
        if form.is_valid() and formset.is_valid():           
            product_total_qty = {}        # product wise sum
            merchant_product = {}         # merchant-product wise data
            save_posibility = True
            for item_form in formset:
                item_data = item_form.cleaned_data
                if item_data and not item_data.get('DELETE', False):
                    merchant = item_data['merchant'] or None
                    product = item_data['product']
                    quantity = item_data['quantity']
                    sub_total = item_data['sub_total']
                    less = item_data['less']
                    less = (sub_total*less)/100
                    # Save MemoItem

                    merchant_id = merchant.id if merchant else 0
                    key = (merchant_id, product.id)
                    # Product wise total check
                    product_total_qty.setdefault(product.id, 0)
                    if product_total_qty[product.id] + quantity > product.quantity:
                        save_posibility = False
                    else:
                        product_total_qty[product.id] += quantity
                        if key in merchant_product:
                            merchant_product[key]["quantity"] += quantity
                        else:
                            merchant_product[key] = {
                                "merchant": merchant,
                                "product": product,
                                "quantity": quantity,
                                "sub_total": sub_total,
                                "less": less,
                            }

            if save_posibility == True:
                current_memo = form.save(commit=False)
                current_memo.customer = form.cleaned_data.get("customer")
                current_memo.total = 0
                current_memo.created_by=request.user
                current_memo.save()
                update_customer = Customer.objects.get(id=form.cleaned_data.get("customer").id)
                memo_items = []

                for data in merchant_product.values():
                    memo_items.append(
                        MemoItem(
                            memo=current_memo,
                            merchant=data["merchant"],
                            product=data["product"],
                            quantity=data["quantity"],
                            sub_total=data["sub_total"],
                            less=data["less"],
                            total_with_less=data["sub_total"] - data["less"],
                            created_by=request.user
                        )
                    )
                    product = Product.objects.get(id=data["product"].id)
                    product.quantity -= data["quantity"]
                    product.total_sale_number += data["quantity"]
                    product.total_sale_amount += (data["sub_total"]-data["less"])
                    product.save()

                    current_memo.total += data["sub_total"]
                    current_memo.total_less += data["less"]
                    current_memo.total_with_less += (data["sub_total"]-data["less"])
                    current_memo.total_due += (data["sub_total"]-data["less"])
                    update_customer.total_buy_product += data["quantity"]
                    update_customer.save()
                    current_memo.save()

                    if data["merchant"]:
                        merchant_info=Customer.objects.get(id=data["merchant"].id)
                        merchant_info.total_buy_product += data["quantity"]
                        merchant_info.total_buy_amount += (data["sub_total"]-data["less"])
                        merchant_info.total_due += (data["sub_total"]-data["less"])
                        merchant_info.last_due_amount = (data["sub_total"]-data["less"])
                        merchant_info.save()

                update_customer.total_buy_amount += current_memo.total_with_less 
                update_customer.total_due += current_memo.total_with_less 
                update_customer.last_due_amount = current_memo.total_with_less 
                update_customer.save()

                MemoItem.objects.bulk_create(memo_items)
                MerchantBuyHistory.objects.bulk_create(memo_items)
                messages.success(request, "ক্রয়ে সফল হয়েছেন")
            else:
                messages.error(request, "স্টোক থেকে বেশি দিয়েছেন! ")
            return redirect('author:sell-information')
        else:
            print(formset.errors)
            messages.error(request, "সঠিক তথ্য দিন")
            return redirect('author:regular-buyer-memo')
    else:
        form = RegularMemoForm()
        formset = MemoItemFormSet(queryset=MemoItem.objects.none())
        products = Product.objects.all().order_by("-created_at")
        sr = Customer.objects.filter(customer_type="SR").order_by("-created_at")
        merchants = Customer.objects.filter(customer_type="Merchant").order_by("-created_at")
        return render(request, "author/sr_memo.html", {    # For Regular Customer
            "form": form,
            "formset": formset,
            "products": products,
            "srs": sr,
            "merchants": merchants
        })

@superuser_required
def customer_memo(request):
    if request.method == "POST":
        form = MemoForm(request.POST)
        formset = MemoItemFormSet(request.POST,queryset=MemoItem.objects.none())
        saved_product=[]

        if form.is_valid() and formset.is_valid():
            memo = form.save(commit=False)
            memo.total = 0
            memo.created_by=request.user
            memo.save()
            for item_form in formset:
                item_data = item_form.cleaned_data
                if item_data and not item_data.get('DELETE', False):
                    product = item_data['product']
                    quantity = item_data['quantity']
                    sub_total = item_data['sub_total']
                    less = item_data['less']
                    # Save MemoItem
                    if product.id in saved_product:
                        # messages.error(request, "একই পণ্যকে ২ বার নেওয়া যাবে না । ")
                        continue
                    else:
                        saved_product.append(product.id)
                    MemoItem.objects.create(
                        memo=memo,
                        product=product,
                        quantity=quantity,
                        sub_total=sub_total,
                        less=less,
                        total_with_less=sub_total-less,
                        created_by=request.user
                    )

                    # Update product stock & sales
                    product.quantity -= quantity
                    product.total_sale_number += quantity
                    product.total_sale_amount += sub_total
                    product.save()
                    # Update memo totals
                    memo.total += sub_total
                    memo.total_less += less
                    memo.total_with_less += sub_total - less 
            memo.save()
            messages.success(request, "ক্রয়ে সফল হয়েছেন")
            return redirect('author:sell-information')
        else:
            print(formset.errors)
            messages.error(request, "সঠিক তথ্য দিন")
            return redirect('author:irregular-buyer-memo')
    else:
        form = MemoForm()
        formset = MemoItemFormSet(queryset=MemoItem.objects.none())
        products = Product.objects.all().order_by("-created_at")
        return render(request, "author/customer_memo.html", {
            "form": form,
            "formset": formset,
            "products": products
        })

@superuser_required
def memo_by_date(request):
    date_str = request.GET.get('date')
    if date_str:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        start = datetime.combine(selected_date, datetime.min.time())
        end = datetime.combine(selected_date + timedelta(days=1), datetime.min.time())

        memos = Memo.objects.filter(
            date__gte=start,
            date__lt=end
        ).order_by("-date")
    else:
        memos = Memo.objects.none()
    return render(request,"author/sell_information.html",{'memos':memos}) 

@superuser_required
def memo_by_date_with_retailer(request):
    id = request.GET.get("customer_id")
    customer=Customer.objects.get(id=id)
    date_str = request.GET.get('date')
    if date_str:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        start = datetime.combine(selected_date, datetime.min.time())
        end = datetime.combine(selected_date + timedelta(days=1), datetime.min.time())

        memos = RetailerMemo.objects.filter(
            customer=Customer.objects.get(id=id),
            date__gte=start,
            date__lt=end
        ).order_by("-date")
    else:
        memos = RetailerMemo.objects.none()
    return render(request,"author/retailer_sale_list.html",{'memos':memos,'customer':customer}) 

@superuser_required
@role_required(['Admin'])
def delete_retailer_memo(request, memo_id,customer_id):
    memo = RetailerMemo.objects.get(id=memo_id)
    memo_items = RetailerMemoItem.objects.filter(memo=memo)
    for item in memo_items:
        # item.product = RetailerProduct instance
        retailer_product = item.product
        retailer_product.quantity += item.quantity   # delete করলে পণ্য ফেরত যাবে
        retailer_product.total_sale_number -= item.quantity 
        retailer_product.total_sale_amount -= (item.sub_total-item.less)  
        retailer_product.save()
    # delete memo
    memo.delete()
    messages.success(request, "Delete Successfully")
    return redirect("author:retailer-sale-list",int(customer_id))

@superuser_required
@role_required(['Admin'])
def delete_memo(request,id):
    memo = Memo.objects.get(id=id)
    if memo.customer:
        if memo.customer.customer_type == "Retailer":
            memoItems = MemoItem.objects.filter(memo=memo)
            for item in memoItems:
                try:
                    retailer_checkproduct = RetailerProduct.objects.get(
                        customer=memo.customer,
                        product=item.product
                    )
                except Exception as e:
                    messages.error(request,e) 
                    return redirect('author:sell-information')
                if retailer_checkproduct.quantity < item.quantity: 
                    messages.error(request,"Not Enough Product !") 
                    return redirect('author:sell-information')
            for item in memoItems:
                retailerproduct = RetailerProduct.objects.get(
                    customer=memo.customer,
                    product=item.product
                )
                removed_cost = Decimal(item.sub_total - item.less)
                removed_qty = item.quantity
                old_qty = retailerproduct.quantity
                old_total_cost = retailerproduct.cost_rate * old_qty
                new_qty = old_qty - removed_qty
                new_total_cost = old_total_cost - removed_cost

                retailerproduct.quantity = new_qty
                # if new_qty == 0:
                #     retailerproduct.cost_rate = Decimal(new_total_cost / 1)
                # else:
                #     retailerproduct.cost_rate = Decimal(new_total_cost / new_qty)
                retailerproduct.save()
                # 🔹 Main Product restore
                try:
                    product = item.product
                    product.quantity += removed_qty
                    product.total_sale_number -= removed_qty
                    product.total_sale_amount -= removed_cost
                    product.save()
                except:
                    messages.error(request,"ডিলিট করা সম্ভব না।")
                    return redirect('author:sell-information')
                # 🔹 Customer update
                customer = memo.customer
                customer.total_buy_product -= removed_qty
                customer.total_buy_amount -= removed_cost
                customer.total_due -= removed_cost
                customer.save()
            
        elif memo.customer.customer_type == "SR":
            memoItems = MemoItem.objects.filter(memo=memo)
            for item in memoItems:
                try:
                    product = Product.objects.get(id=item.product.id)
                except:
                    messages.error(request,"ডিলিট করা সম্ভব না।")
                    return redirect('author:sell-information')
                product.quantity += item.quantity
                product.total_sale_number -= item.quantity
                product.total_sale_amount -= (item.sub_total-item.less)
                product.save()
                memo.customer.total_buy_product-= item.quantity
                memo.customer.total_buy_amount-= (item.sub_total-item.less)
                memo.customer.total_due-= (item.sub_total-item.less)
                memo.customer.save()
                if item.merchant:
                    merchant = Customer.objects.get(id=item.merchant.id)
                    merchant.total_buy_product-= item.quantity
                    merchant.total_buy_amount-= (item.sub_total-item.less)
                    merchant.total_due-= (item.sub_total-item.less)
                    merchant.save()
    else:    
        memoItems = MemoItem.objects.filter(memo=memo)
        for item in memoItems:
            try:
                product = Product.objects.get(id=item.product.id)
            except:
                messages.error(request,"ডিলিট করা সম্ভব না।")
                return redirect('author:sell-information')
            product.quantity += item.quantity
            product.total_sale_number -= item.quantity
            product.total_sale_amount -= item.sub_total
            product.save()   
    memo.delete()
    messages.success(request,"Delete Successfully")
    return redirect('author:sell-information')

@superuser_required
def memo_details(request,id):
    memo = Memo.objects.get(id=id)
    memoItems = MemoItem.objects.filter(memo=memo)
    print_time = timezone.now()
    customer = '0'
    if memo.customer:
        customer = Customer.objects.get(id=memo.customer.id)
    total = 0
    for item in memoItems:
        total += (item.sub_total or 0)
    return render(request,"author/memo_details.html",{'memo':memo,'memoItems':memoItems,'total':total,'customer':customer,'print_time':print_time})

@superuser_required
def retailer_memo_details(request,id):
    memo = RetailerMemo.objects.get(id=id)
    memoItems = RetailerMemoItem.objects.filter(memo=memo)
    print_time = timezone.now()
    customer = '0'
    if memo.customer:
        customer = Customer.objects.get(id=memo.customer.id)
    total = 0
    for item in memoItems:
        total += (item.sub_total or 0)
    return render(request,"author/retailer_memo_details.html",{'memo':memo,'memoItems':memoItems,'customer':customer,'print_time':print_time})

@superuser_required
def memo_details_with_name(request,id):
    memo = Memo.objects.get(id=id)
    memoItems = MemoItem.objects.filter(memo=memo)
    print_time = timezone.now()
    customer = '0'
    if memo.customer:
        customer = Customer.objects.get(id=memo.customer.id)
    total = 0
    for item in memoItems:
        total += (item.sub_total or 0)
    return render(request,"author/memo_details_with_name.html",{'memo':memo,'memoItems':memoItems,'total':total,'customer':customer,'print_time':print_time})



@superuser_required
def sell_information(request):
    today = timezone.localdate()
    tomorrow = today + timedelta(days=1)
    memos = Memo.objects.filter(
        date__gte=today,
        date__lt=tomorrow
    ).order_by("-date")

    return render(request,"author/sell_information.html",{'memos':memos})

@superuser_required
def retailer_sale_history(request, id):
    customer = Customer.objects.get(id=id)
    # ---------- Date Handling ----------
    date_str = request.GET.get("date")
    if date_str:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        today = datetime.combine(selected_date, datetime.min.time())
    else:
        today = datetime.combine(datetime.now().date(), datetime.min.time())
    tomorrow = today + timedelta(days=1)
    # ---------- Sales Data ----------
    sales_data = (
        RetailerMemoItem.objects.filter(
            memo__customer=customer,     # ← গুরুত্বপূর্ণ!
            date__gte=today,
            date__lt=tomorrow
        )
        .values(
            'product__product__id',      # RetailerProduct → Product → id
            'product__product__name',    # RetailerProduct → Product → name
            'product__product__company__company_name',
        )
        .annotate(
            total_quantity=Sum('quantity'),
            total_sale_amount=Sum('sub_total')-Sum('less'),
            total_cost=Sum(
                F('quantity') * F('product__cost_rate'),
                output_field=DecimalField()
            )
        )
        .annotate(
            profit=F('total_sale_amount') - F('total_cost')
        )
        .order_by('product__product__name')
    )
    # ---------- Total Summary ----------
    totals = (
        RetailerMemoItem.objects.filter(
            memo__customer=customer,
            date__gte=today,
            date__lt=tomorrow
        )
        .aggregate(
            total_product=Sum('quantity'),
            total_sale=Sum('sub_total')-Sum('less'),
            total_cost=Sum(
                F('quantity') * F('product__cost_rate'),
                output_field=DecimalField()
            )
        )
    )
    totals['total_profit'] = (
        (totals['total_sale'] or 0) -
        (totals['total_cost'] or 0)
    )
    context = {
        "sales_data": sales_data,
        "totals": totals,
        "date": today.date(),
        "customer": customer,
    }
    return render(request, "author/retailer_sale_history.html", context)

@superuser_required
def retailer_payment(request,id):
    customer = Customer.objects.get(id=id)
    if request.method == 'POST':    
        amount = request.POST.get("payment", "").strip()
        amount = Decimal(amount)
        customer.total_paid += Decimal(amount)
        customer.total_due -= Decimal(amount)
        customer.last_paid_amount = Decimal(amount)
        customer.save()
        PaymentHistory.objects.create(customer=customer,total_paid=amount,created_by=request.user)
        messages.success(request,"Payment Successful !")
        return redirect(request.path)
    return render(request, "author/retailer_payment.html",{'customer':customer})

from decimal import Decimal

@superuser_required
def sr_payment(request, id):
    customer = Customer.objects.get(id=id)
    merchants = Customer.objects.filter(customer_type="Merchant")
    if request.method == "POST":
        formset = SrPaymentFormSet(request.POST)
        if formset.is_valid():   # ✅ MUST
            total_paid = Decimal("0")
            # 🔹 parent history create
            sr_history = SrPaymentHistory.objects.create(
                sr=customer,
                created_by=request.user,
                total_paid=0
            )
            for form in formset:
                if not form.cleaned_data or form.cleaned_data.get("DELETE"):
                    continue
                merchant = form.cleaned_data["merchant"]
                amount = form.cleaned_data["amount"]
                SrPaymentDetails.objects.create(
                    sr_history=sr_history,
                    merchant=merchant,
                    amount=amount,
                    created_by=request.user
                )
                total_paid += amount
                # 🔻 merchant হিসাব update (optional but logical)
                merchant.total_paid += amount
                merchant.total_due -= amount
                merchant.last_paid_amount = amount
                merchant.save()
            # 🔻 SR / Customer হিসাব update
            sr_history.total_paid = total_paid
            sr_history.save()
            customer.total_paid += total_paid
            customer.last_paid_amount = total_paid
            customer.total_due -= total_paid
            customer.save()
            messages.success(request, "Payment Successful!")
            return redirect(request.path)
    else:
        formset = SrPaymentFormSet(queryset=SrPaymentDetails.objects.none())
    return render(
        request,
        "author/sr_payment.html",
        {
            "customer": customer,
            "formset": formset,
            "merchants": merchants,
        }
    )

@superuser_required
def retailer_payment_history(request,id):
    customer = Customer.objects.get(id=id)
    history = PaymentHistory.objects.filter(customer=customer).order_by("-created_at")
    page_number = request.GET.get('page', 1)        
    paginator = Paginator(history, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request, "author/retailer_payment_history.html",{'page_obj':page_obj,'customer':customer})

@superuser_required
def sr_payment_history(request,id):
    customer = Customer.objects.get(id=id)
    history = SrPaymentHistory.objects.filter(sr=customer).order_by("-created_at")
    page_number = request.GET.get('page', 1)        
    paginator = Paginator(history, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request, "author/sr_payment_history.html",{'page_obj':page_obj,'customer':customer})

@superuser_required
def retailer_due_history(request,id):
    date_str = request.GET.get("date")
    customer = Customer.objects.get(id=id)
    history = 0
    if date_str:
        selected_date = timezone.datetime.strptime(date_str, "%Y-%m-%d").date()
        today = datetime.combine(selected_date, datetime.min.time())
        tomorrow = datetime.combine(selected_date + timedelta(days=1), datetime.min.time())
        history = Memo.objects.filter(customer=customer,date__gte=today,date__lt=tomorrow)
    else:

        history = Memo.objects.filter(customer=customer).order_by("-date")
    page_number = request.GET.get('page', 1)        
    paginator = Paginator(history, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request, "author/retailer_due_history.html",{'page_obj':page_obj,'customer':customer})

@superuser_required
def sr_payment_list(request):
    customer = Customer.objects.filter(customer_type='SR')
    if request.method == 'POST':
        query = 0
        try:
            query = request.POST.get("search").strip()
        except:
            query = request.GET.get("search").strip()
        try:
            if query:
                customer = customer.filter(
                    Q(name__icontains=query) |
                    Q(phone__icontains=query) |
                    Q(address__icontains=query) 
                )
        except Exception as e:
            messages.error(request,e)
    page_number = request.GET.get('page', 1)        
    paginator = Paginator(customer, 100)            
    page_obj = paginator.get_page(page_number)
    return render(request, "author/sr_payment_list.html",{'page_obj':page_obj})

@superuser_required
def retailer_sale_list(request,retailer_id):
    today = timezone.localdate()
    tomorrow = today + timedelta(days=1)
    customer=Customer.objects.get(id=retailer_id)
    memos = RetailerMemo.objects.filter(
        customer=customer,
        date__gte=today,
        date__lt=tomorrow
    ).order_by("-date")
    return render(request,"author/retailer_sale_list.html",{'memos':memos,'customer':customer})

@superuser_required
def retailer_buy_list(request, retailer_id, product_id):
    customer = Customer.objects.get(id=retailer_id)
    memos = RetailerBuyList.objects.filter(
        retailer=customer,
        product_id=product_id
    ).order_by("-created_at")
    if request.method == "POST":
        date_str = request.POST.get("date")   # ✅ POST থেকে নিন
        if date_str:
            selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            start = datetime.combine(selected_date, datetime.min.time())
            end = datetime.combine(selected_date + timedelta(days=1), datetime.min.time())
            memos = memos.filter(
                created_at__gte=start,
                created_at__lt=end
            )
    return render(
        request,
        "author/retailer_buy_list.html",
        {
            "memos": memos,
            "customer": customer
        }
    )

# Memo End


# Database Download
@superuser_required
def database_download(request):
    db_name = "rajes"
    db_user = "root"
    db_pass = "root"
    db_host = "127.0.0.1"
    db_port = "3306"

    # mysqldump কমান্ড বানানো
    command = [
        "mysqldump",
        "-h", db_host,
        "-P", db_port,
        "-u", db_user,
        f"-p{db_pass}",
        db_name,
    ]

    # fresh dump তৈরি
    dump = subprocess.check_output(command)

    # HTTP Response এর মাধ্যমে ফাইল ডাউনলোড শুরু
    response = HttpResponse(dump, content_type="application/sql")
    response["Content-Disposition"] = f'attachment; filename="Rajes_Brothers.sql"'
    return response

# Client Informations
@superuser_required
def add_client(request):
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        client = form.save(commit=False)
        client.created_by = request.user
        form.save()
        messages.success(request, "তথ্য সংরক্ষণ হয়েছে !")
        return redirect('author:client-list')
    else:
        form = CustomerForm()
    return render(request,"author/add_client.html",{'form':form})

@superuser_required
def edit_client(request,pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, "তথ্য পরিবর্তন হয়েছে !")
            return redirect("author:client-list")
        else:
            messages.error(request, "এই নামে গ্রাহক আগে থেকেই আছে!")
    else:
        form = CustomerForm(instance=customer)
    return render(request,"author/add_client.html",{'form':form})

@superuser_required
def client_list(request):
    clients = Customer.objects.all().order_by('-created_at')
    page_number = request.GET.get("page", 1)
    paginator = Paginator(clients, 100) 
    page_obj = paginator.get_page(page_number)
    return render(request,"author/clients.html",{'page_obj':page_obj})

@superuser_required
def client_search(request):
    
    customer = Customer.objects.all()
    query = 0
    try:
        query = request.POST.get("search").strip()
    except:
        query = request.GET.get("search").strip()
    try:
        if query:
            customer = customer.filter(
                Q(customer_type__icontains=query) | 
                Q(name__icontains=query) |
                Q(phone__icontains=query) |
                Q(address__icontains=query) 
            )
    except Exception as e:
        messages.error(request,e)
        
    page_number = request.GET.get("page", 1)
    paginator = Paginator(customer, 100) 
    page_obj = paginator.get_page(page_number)
    return render(request,"author/clients.html",{'page_obj':page_obj,'query':query})
    

@superuser_required
def client_details(request,pk):
    today = timezone.localdate()
    tomorrow = today + timedelta(days=1)
    memos = Memo.objects.filter(
        customer=pk
    ).order_by("-date")

    for memo in memos:
        memo.current_total = memo.total
    return render(request,"author/sell_information.html",{'memos':memos})



























