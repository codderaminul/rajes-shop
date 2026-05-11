from django.db.models.signals import post_save
from django.dispatch import receiver
from author.models import Product, ProductAddHistory

@receiver(post_save, sender=Product)
def create_product_history(sender, instance, created, **kwargs):
    if created:
        ProductAddHistory.objects.create(
            product=instance,
            company_name=instance.company,
            product_name=instance.name,
            quantity=instance.quantity
        )
