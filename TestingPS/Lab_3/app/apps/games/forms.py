from django import forms


class SlotBetForm(forms.Form):
    bet = forms.DecimalField(min_value=2, max_value=100000, max_digits=14, decimal_places=2)


class RouletteBetForm(forms.Form):
    BET_CHOICES = [
        ("RED", "Красное"),
        ("BLACK", "Чёрное"),
        ("ZERO", "Зеро"),
    ]
    bet = forms.DecimalField(min_value=2, max_value=100000, max_digits=14, decimal_places=2)
    bet_on = forms.ChoiceField(choices=BET_CHOICES)
