from django.db import models


class Product(models.Model):
    title = models.CharField(max_length=500, null=True, blank=True)
    color = models.CharField(max_length=100, null=True, blank=True)
    memory = models.CharField(max_length=100, null=True, blank=True)
    manufacturer = models.CharField(max_length=200, null=True, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    photos = models.JSONField(default=list, blank=True)
    product_code = models.CharField(max_length=50, null=True, blank=True)
    review_count = models.IntegerField(null=True, blank=True)
    screen_diagonal = models.CharField(max_length=50, null=True, blank=True)
    screen_resolution = models.CharField(max_length=100, null=True, blank=True)
    specifications = models.JSONField(default=dict, blank=True)
    source = models.CharField(max_length=50, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title or 'No title'

    class Meta:
        db_table = 'products'
