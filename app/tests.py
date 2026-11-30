from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .forms import TaskForm
from .models import Task


class TaskTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="student1", password="1")
        self.other = User.objects.create_user(username="student2", password="2")
        self.foreign = Task.objects.create(owner=self.other, title="Чужая задача")
        for i in range(12):
            if i < 7:
                status = "todo"
            elif i < 10:
                status = "in_progress"
            else:
                status = "done"
            Task.objects.create(owner=self.user, title=f"Задача {i + 1}", status=status)
        self.task = Task.objects.filter(owner=self.user).first()
        self.client.force_login(self.user)

    def test_login_required(self):
        self.client.logout()
        urls = [
            reverse("tasks:list"),
            reverse("tasks:create"),
            reverse("tasks:detail", args=[self.task.pk]),
            reverse("tasks:update", args=[self.task.pk]),
            reverse("tasks:delete", args=[self.task.pk]),
        ]
        for url in urls:
            response = self.client.get(url)
            self.assertRedirects(response, reverse("login") + "?next=" + url)

    def test_login_and_logout(self):
        self.client.logout()
        response = self.client.post(reverse("login"), {"username": "student1", "password": "wrong"})
        self.assertTrue(response.context["form"].errors)
        response = self.client.post(reverse("login"), {"username": "student1", "password": "1"})
        self.assertRedirects(response, reverse("tasks:list"))
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"))
        self.assertEqual(self.client.get(reverse("tasks:list")).status_code, 302)

    def test_own_tasks(self):
        response = self.client.get(reverse("tasks:list"))
        self.assertEqual(response.context["paginator"].count, 12)
        self.assertNotContains(response, "Чужая задача")
        expected = list(Task.objects.filter(owner=self.user).order_by("-created_at", "-id")[:5])
        self.assertEqual(list(response.context["tasks"]), expected)

    def test_pagination(self):
        for page, count in [(1, 5), (2, 5), (3, 2)]:
            response = self.client.get(reverse("tasks:list"), {"page": page})
            self.assertEqual(len(response.context["tasks"]), count)
            self.assertEqual(response.context["paginator"].num_pages, 3)
        response = self.client.get(reverse("tasks:list"), {"page": "wrong"})
        self.assertEqual(response.status_code, 404)

    def test_status_filter(self):
        response = self.client.get(reverse("tasks:list"), {"status": "todo"})
        self.assertEqual(response.context["paginator"].count, 7)
        for task in response.context["tasks"]:
            self.assertEqual(task.status, "todo")
        self.assertContains(response, "?page=2&amp;status=todo")
        response = self.client.get(reverse("tasks:list"), {"status": "todo", "page": 2})
        self.assertEqual(len(response.context["tasks"]), 2)
        self.assertContains(response, "?page=1&amp;status=todo")
        response = self.client.get(reverse("tasks:list"), {"status": "wrong"})
        self.assertEqual(response.context["paginator"].count, 12)

    def test_empty_list(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("tasks:list"), {"status": "done"})
        self.assertContains(response, "Задач с таким статусом пока нет")
        self.foreign.delete()
        response = self.client.get(reverse("tasks:list"))
        self.assertContains(response, "У вас пока нет задач")

    def test_create_task(self):
        response = self.client.post(reverse("tasks:create"), {
            "title": "  Новая запись  ", "description": "Текст", "status": "todo",
            "owner": self.other.pk,
        })
        self.assertRedirects(response, reverse("tasks:list"))
        task = Task.objects.get(title="Новая запись")
        self.assertEqual(task.owner, self.user)
        self.assertEqual(task.description, "Текст")
        self.assertEqual(task.status, "todo")
        self.assertEqual(list(TaskForm().fields), ["title", "description", "status"])

    def test_invalid_form(self):
        count = Task.objects.count()
        for title, status in [("", "todo"), ("   ", "todo"), ("Я" * 151, "todo"), ("Задача", "wrong")]:
            response = self.client.post(reverse("tasks:create"), {
                "title": title, "description": "Введённый текст", "status": status,
            })
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["form"].errors)
            self.assertContains(response, "Введённый текст")
        self.assertEqual(Task.objects.count(), count)
        form = TaskForm({"title": " " + "Я" * 150 + " ", "status": "todo"})
        self.assertTrue(form.is_valid())

    def test_detail(self):
        self.task.description = "<b>Описание</b>"
        self.task.save()
        response = self.client.get(reverse("tasks:detail", args=[self.task.pk]))
        self.assertContains(response, self.task.title)
        self.assertContains(response, "&lt;b&gt;Описание&lt;/b&gt;")
        self.assertContains(response, self.task.get_status_display())
        self.assertContains(response, "Дата создания")
        self.assertContains(response, "Последнее изменение")

    def test_update_task(self):
        created_at = self.task.created_at
        url = reverse("tasks:update", args=[self.task.pk])
        response = self.client.get(url)
        self.assertEqual(response.context["form"]["title"].value(), self.task.title)
        response = self.client.post(url, {
            "title": "Изменено", "description": "Новый текст", "status": "done",
            "owner": self.other.pk,
        })
        self.assertRedirects(response, reverse("tasks:detail", args=[self.task.pk]))
        self.task.refresh_from_db()
        self.assertEqual(self.task.title, "Изменено")
        self.assertEqual(self.task.status, "done")
        self.assertEqual(self.task.owner, self.user)
        self.assertEqual(self.task.created_at, created_at)
        self.client.post(url, {"title": " ", "status": "todo"})
        self.task.refresh_from_db()
        self.assertEqual(self.task.title, "Изменено")
        self.assertEqual(self.task.status, "done")

    def test_delete_task(self):
        url = reverse("tasks:delete", args=[self.task.pk])
        response = self.client.get(url)
        self.assertContains(response, self.task.title)
        self.assertContains(response, "Отмена")
        self.assertTrue(Task.objects.filter(pk=self.task.pk).exists())
        self.assertEqual(self.client.get(reverse("tasks:detail", args=[self.task.pk])).status_code, 200)
        response = self.client.post(url)
        self.assertRedirects(response, reverse("tasks:list"))
        self.assertFalse(Task.objects.filter(pk=self.task.pk).exists())

    def test_foreign_task_access(self):
        response = self.client.get(reverse("tasks:detail", args=[self.foreign.pk]))
        self.assertEqual(response.status_code, 404)
        for name in ["update", "delete"]:
            url = reverse("tasks:" + name, args=[self.foreign.pk])
            self.assertEqual(self.client.get(url).status_code, 404)
            response = self.client.post(url, {"title": "Изменено", "status": "done"})
            self.assertEqual(response.status_code, 404)
        self.foreign.refresh_from_db()
        self.assertEqual(self.foreign.title, "Чужая задача")
        self.assertEqual(self.foreign.status, "todo")

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(reverse("login"), {}).status_code, 403)
        client.force_login(self.user)
        urls = [
            reverse("tasks:create"),
            reverse("tasks:update", args=[self.task.pk]),
            reverse("tasks:delete", args=[self.task.pk]),
            reverse("logout"),
        ]
        for url in urls:
            self.assertEqual(client.post(url, {}).status_code, 403)

    def test_admin(self):
        admin = User.objects.create_superuser(username="admin", password="3")
        self.client.force_login(admin)
        response = self.client.get(reverse("admin:app_task_changelist"))
        self.assertContains(response, "Чужая задача")
        response = self.client.get(reverse("tasks:list"))
        self.assertEqual(response.context["paginator"].count, 0)
        response = self.client.get(reverse("tasks:update", args=[self.foreign.pk]))
        self.assertEqual(response.status_code, 404)
