from django import forms
from .models import Cliente


class ClienteForm(forms.ModelForm):

    class Meta:
        model = Cliente

        fields = [
            'nombre',
            'telefono',
            'direccion',
            'referencia'
        ]

        widgets = {
            'nombre': forms.TextInput(attrs={
                'placeholder': 'Nombre completo'
            }),

            'telefono': forms.TextInput(attrs={
                'placeholder': 'Número de teléfono'
            }),

            'direccion': forms.TextInput(attrs={
                'placeholder': 'Dirección de entrega'
            }),

            'referencia': forms.TextInput(attrs={
                'placeholder': 'Referencia (opcional)'
            }),
        }

    def clean_nombre(self):
        nombre = self.cleaned_data['nombre'].strip()

        if not nombre:
            raise forms.ValidationError('Ingrese su nombre.')

        return nombre

    def clean_telefono(self):
        telefono = self.cleaned_data['telefono'].strip()

        if not telefono.isdigit() or len(telefono) < 7:
            raise forms.ValidationError(
                'Ingrese un número de teléfono válido.'
            )

        return telefono