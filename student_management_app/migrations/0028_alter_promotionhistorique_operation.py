from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('student_management_app', '0027_disciplinetrimestre_absences_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='promotionhistorique',
            name='operation',
            field=models.CharField(choices=[('promotion', 'Promotion'), ('redoublement', 'Redoublement'), ('changement_classe', 'Changement de classe'), ('sortie', 'Sortie'), ('archivage', 'Archivage')], max_length=50),
        ),
    ]
