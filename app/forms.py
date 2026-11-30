from django import forms
from .models import Task


class TaskForm(forms.ModelForm):
    title = forms.CharField(label="Название", max_length=150, strip=True)

    class Meta:
        model = Task
        fields = ["title", "description", "status"]
        widgets = {"description": forms.Textarea(attrs={"rows": 6})}
