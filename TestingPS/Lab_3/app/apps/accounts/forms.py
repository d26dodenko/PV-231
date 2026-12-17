from django import forms

class LoginForm(forms.Form):
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput)

class DepositForm(forms.Form):
    amount = forms.DecimalField(min_value=1, max_digits=14, decimal_places=2)
    promo_code = forms.CharField(max_length=32, required=False)
