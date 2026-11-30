from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from app.models import Task


class Command(BaseCommand):
    help = "Создать учебные аккаунты: student1 / 1, student2 / 2, admin / 3 и демонстрационные задачи."

    def handle(self, *args, **options):
        users = {}
        for username, password in (("admin", "3"), ("student1", "1"), ("student2", "2")):
            user, created = get_user_model().objects.get_or_create(username=username)
            if created:
                user.set_password(password)
                user.is_staff = user.is_superuser = username == "admin"
                user.save()
                self.stdout.write(f"{username}: {password}")
            else:
                self.stdout.write(f"{username}: уже существует, пароль не изменён.")
            users[username] = user

        titles = [
            "Изучить техническое задание", "Подготовить структуру проекта",
            "Описать модель задачи", "Настроить административную панель",
            "Добавить авторизацию", "Сделать список задач", "Настроить пагинацию",
            "Добавить фильтр по статусу", "Создать форму задачи", "Проверить права доступа",
            "Написать автоматические тесты", "Подготовить отчёт по практике",
        ]
        for i, title in enumerate(titles):
            if i < 7:
                status = "todo"
            elif i < 10:
                status = "in_progress"
            else:
                status = "done"
            Task.objects.get_or_create(owner=users["student1"], title=title, defaults={
                "description": f"Учебная задача: {title.lower()}.\nПроверить результат выполнения и обновить статус.",
                "status": status,
            })
        Task.objects.get_or_create(owner=users["student2"], title="Личная задача второго пользователя", defaults={
            "description": "Эта задача доступна только второму пользователю.",
        })
        self.stdout.write(self.style.SUCCESS("Демонстрационные данные готовы. Повторный запуск не сбрасывает пароли и задачи."))
