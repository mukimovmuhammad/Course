from django.test import override_settings
from rest_framework.test import APITestCase

from accounts.models import UserProfile
from .models import Courses


@override_settings(SECURE_SSL_REDIRECT=False)
class CourseTests(APITestCase):
    def test_catalog_filters_and_pagination(self):
        Courses.objects.bulk_create([
            Courses(name=f'Django {price}', category='Web', ptice=price, is_active=True)
            for price in range(1, 13)
        ])
        Courses.objects.create(name='Django draft', category='Web', ptice=99)
        Courses.objects.create(name='Flask', category='Web', ptice=99, is_active=True)
        Courses.objects.create(name='Django notes', category='Books', ptice=99, is_active=True)

        query = {'search': 'django', 'category': 'web', 'price_min': 2, 'price_max': 12, 'ordering': '-price'}
        first = self.client.get('/courses/', query)
        self.assertEqual(first.status_code, 200, first.data)
        self.assertEqual(first.data['count'], 11)
        self.assertEqual([item['price'] for item in first.data['results']], list(range(12, 2, -1)))
        second = self.client.get('/courses/', {**query, 'page': 2})
        self.assertEqual(second.data['results'][0]['price'], 2)
        self.assertEqual(self.client.get('/courses/', {'price_min': 'abc'}).status_code, 400)

    def test_permissions_and_purchase(self):
        author = UserProfile.objects.create_user(username='author')
        buyer = UserProfile.objects.create_user(username='buyer')
        staff = UserProfile.objects.create_user(username='staff', is_staff=True)
        self.client.force_authenticate(author)
        created = self.client.post('/courses/create/', {'name': 'Django', 'price': 70}, format='json')
        self.assertEqual(created.status_code, 201, created.data)
        course = f"/courses/{created.data['id']}/"

        self.client.force_authenticate(buyer)
        self.assertEqual(self.client.get(course).status_code, 404)
        self.assertEqual(self.client.put(course + 'moderate/', {'is_active': True}, format='json').status_code, 403)
        self.client.force_authenticate(staff)
        self.assertEqual(self.client.put(course + 'moderate/', {'is_active': True}, format='json').status_code, 200)
        self.client.force_authenticate(buyer)
        self.assertEqual(self.client.post(course + 'purchase/').data['balance'], 30)
        self.assertEqual(self.client.post(course + 'purchase/').status_code, 400)
        buyer.refresh_from_db()
        self.assertEqual(buyer.balance, 30)
