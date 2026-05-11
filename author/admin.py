from django.contrib import admin
from author.models import Role,UserProfile,User,RetailerBuyList,RetailerMemoItem,RetailerMemo,PaymentHistory,SrPaymentHistory,SrPaymentDetails,Company,Product,Customer,Memo,MemoItem,ProductAddHistory,TransferProductItem,TransferProduct,RetailerProduct,MerchantBuyHistory
# Register your models here.
admin.site.register(Company)
admin.site.register(Product)
admin.site.register(Customer)
admin.site.register(Memo)
admin.site.register(MemoItem)
admin.site.register(ProductAddHistory)
admin.site.register(TransferProductItem)
admin.site.register(TransferProduct)
admin.site.register(RetailerProduct)
admin.site.register(MerchantBuyHistory)

admin.site.register(SrPaymentDetails)
admin.site.register(SrPaymentHistory)
admin.site.register(PaymentHistory)
admin.site.register(RetailerMemo)
admin.site.register(RetailerMemoItem)
admin.site.register(RetailerBuyList)
admin.site.register(UserProfile)
admin.site.register(Role)


