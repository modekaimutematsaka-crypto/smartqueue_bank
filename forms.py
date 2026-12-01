from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from .models import Teller


class TellerSignUpForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"id": "password-field"}),
        label="Password",
    )
    password_confirm = forms.CharField(
        widget=forms.PasswordInput(attrs={"id": "password-confirm-field"}),
        label="Confirm Password",
    )
    counter_number = forms.IntegerField(min_value=1, label="Counter Number")

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "password"]

    def clean_counter_number(self):
        number = self.cleaned_data["counter_number"]
        if Teller.objects.filter(counter_number=number).exists():
            raise forms.ValidationError("That counter number is already assigned to another teller.")
        return number

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password_confirm and password != password_confirm:
            self.add_error("password_confirm", "Passwords do not match. Please try again.")
        elif password:
            try:
                validate_password(password)
            except forms.ValidationError as exc:
                self.add_error("password", exc)

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            with transaction.atomic():
                user.save()
                full_name = f"{user.first_name} {user.last_name}".strip()
                Teller.objects.create(
                    user=user,
                    name=full_name or user.username,
                    counter_number=self.cleaned_data["counter_number"],
                )
        return user
