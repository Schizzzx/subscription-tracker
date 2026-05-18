
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('subscriptions', '0005_category_field'),
    ]

    operations = [
        migrations.RenameIndex(
            model_name='candidatesubscription',
            new_name='subscriptio_user_id_a09ecf_idx',
            old_name='subscriptio_user_id_6e9f7a_idx',
        ),
        migrations.RenameIndex(
            model_name='candidatesubscription',
            new_name='subscriptio_user_id_ee0264_idx',
            old_name='subscriptio_user_id_2f841b_idx',
        ),
    ]
