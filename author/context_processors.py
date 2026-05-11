from author.models import Customer

def global_data(request):
    return {
        "retailers": Customer.objects.filter(customer_type="Retailer")
    }