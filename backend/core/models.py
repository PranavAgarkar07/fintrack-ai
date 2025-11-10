from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import User

class Transaction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    description = models.CharField(max_length=255)
    amount = models.FloatField()
    category = models.CharField(max_length=100, blank=True)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.description} - {self.amount}"

class Feedback(models.Model):
    transaction = models.ForeignKey(Transaction, on_delete=models.CASCADE)
    correct_category = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
