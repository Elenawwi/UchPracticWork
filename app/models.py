from django.contrib.auth.models import User
from django.db import models


class Task(models.Model):
    STATUS_CHOICES = [
        ("todo", "Новая"),
        ("in_progress", "В работе"),
        ("done", "Выполнена"),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField("Название", max_length=150)
    description = models.TextField("Описание", blank=True)
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default="todo")
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    updated_at = models.DateTimeField("Дата изменения", auto_now=True)

    def __str__(self):
        return self.title
