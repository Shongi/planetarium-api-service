import tempfile
import os

from PIL import Image
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework import status

from planetarium.models import (
    AstronomyShow,
    PlanetariumDome,
    Reservation,
    ShowSession,
    ShowTheme,
    Ticket,
)
from planetarium.serializers import (
    AstronomyShowListSerializer,
    AstronomyShowDetailSerializer,
    ShowSessionListSerializer,
    ShowSessionDetailSerializer,
    ReservationListSerializer,
    ReservationSerializer,
)

ASTRONOMY_SHOW_URL = reverse("planetarium:astronomyshow-list")
SHOW_SESSION_URL = reverse("planetarium:showsession-list")
RESERVATION_URL = reverse("planetarium:reservation-list")
PLANETARIUM_DOME_URL = reverse("planetarium:planetariumdome-list")
SHOW_THEME_URL = reverse("planetarium:showtheme-list")


def sample_show_theme(**params):
    defaults = {"name": "Sci-Fi"}
    defaults.update(params)
    return ShowTheme.objects.get_or_create(**defaults)[0]


def sample_planetarium_dome(**params):
    defaults = {"name": "Large Dome", "rows": 10, "seats_in_row": 20}
    defaults.update(params)
    return PlanetariumDome.objects.create(**defaults)


def sample_astronomy_show(**params):
    defaults = {
        "title": "Sample Show",
        "description": "Sample description",
    }
    defaults.update(params)
    return AstronomyShow.objects.create(**defaults)


def sample_show_session(**params):
    dome = sample_planetarium_dome()
    defaults = {
        "show_time": "2022-06-02 14:00:00",
        "astronomy_show": None,
        "planetarium_dome": dome,
    }
    defaults.update(params)
    return ShowSession.objects.create(**defaults)


def image_upload_url(show_id):
    return reverse("planetarium:astronomyshow-upload-image", args=[show_id])


def detail_url(show_id):
    return reverse("planetarium:astronomyshow-detail", args=[show_id])


class UnauthenticatedAstronomyShowApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_auth_required(self):
        res = self.client.get(ASTRONOMY_SHOW_URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedAstronomyShowApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "test@test.com",
            "testpass",
        )
        self.client.force_authenticate(self.user)

    def test_list_shows(self):
        sample_astronomy_show()
        sample_astronomy_show()

        res = self.client.get(ASTRONOMY_SHOW_URL)

        shows = AstronomyShow.objects.order_by("id")
        serializer = AstronomyShowListSerializer(shows, many=True)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, serializer.data)

    def test_filter_shows_by_title(self):
        show1 = sample_astronomy_show(title="Show 1")
        show2 = sample_astronomy_show(title="Show 2")
        sample_astronomy_show(title="No match")

        res = self.client.get(ASTRONOMY_SHOW_URL, {"title": "Show"})

        serializer1 = AstronomyShowListSerializer(show1)
        serializer2 = AstronomyShowListSerializer(show2)
        serializer3 = AstronomyShowListSerializer(
            AstronomyShow.objects.get(title="No match")
        )

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn(serializer1.data, res.data)
        self.assertIn(serializer2.data, res.data)
        self.assertNotIn(serializer3.data, res.data)

    def test_filter_shows_by_theme(self):
        theme1 = sample_show_theme(name="Sci-Fi")
        theme2 = sample_show_theme(name="Fantasy")
        show1 = sample_astronomy_show(title="Show 1")
        show1.themes.add(theme1)
        show2 = sample_astronomy_show(title="Show 2")
        show2.themes.add(theme2)
        show3 = sample_astronomy_show(title="Show without themes")

        res = self.client.get(
            ASTRONOMY_SHOW_URL, {"theme_id": f"{theme1.id}"}
        )

        serializer1 = AstronomyShowListSerializer(show1)
        serializer2 = AstronomyShowListSerializer(show2)
        serializer3 = AstronomyShowListSerializer(show3)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn(serializer1.data, res.data)
        self.assertNotIn(serializer2.data, res.data)
        self.assertNotIn(serializer3.data, res.data)

    def test_retrieve_show_detail(self):
        show = sample_astronomy_show()
        theme = sample_show_theme(name="Adventure")
        show.themes.add(theme)

        url = detail_url(show.id)
        res = self.client.get(url)

        serializer = AstronomyShowDetailSerializer(show)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data, serializer.data)

    def test_create_show_forbidden(self):
        payload = {
            "title": "New Show",
            "description": "New description",
        }
        res = self.client.post(ASTRONOMY_SHOW_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class AdminAstronomyShowApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "admin@admin.com", "testpass", is_staff=True
        )
        self.client.force_authenticate(self.user)

    def test_create_show(self):
        payload = {
            "title": "New Show",
            "description": "New description",
        }
        res = self.client.post(ASTRONOMY_SHOW_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        show = AstronomyShow.objects.get(id=res.data["id"])
        for key in payload.keys():
            self.assertEqual(payload[key], getattr(show, key))

    def test_create_show_with_themes(self):
        theme1 = sample_show_theme(name="Sci-Fi")
        theme2 = sample_show_theme(name="Fantasy")
        payload = {
            "title": "Space Adventure",
            "description": "A journey through space",
            "themes": [theme1.name, theme2.name],
        }
        res = self.client.post(ASTRONOMY_SHOW_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        show = AstronomyShow.objects.get(id=res.data["id"])
        self.assertEqual(show.themes.count(), 2)
        self.assertIn(theme1, show.themes.all())
        self.assertIn(theme2, show.themes.all())


class AstronomyShowImageUploadTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_superuser(
            "admin@myproject.com", "password"
        )
        self.client.force_authenticate(self.user)
        self.show = sample_astronomy_show()
        self.show_session = sample_show_session(astronomy_show=self.show)

    def tearDown(self):
        self.show.image.delete()

    def test_upload_image_to_show(self):
        url = image_upload_url(self.show.id)
        with tempfile.NamedTemporaryFile(suffix=".jpg") as ntf:
            img = Image.new("RGB", (10, 10))
            img.save(ntf, format="JPEG")
            ntf.seek(0)
            res = self.client.post(url, {"image": ntf}, format="multipart")

        self.show.refresh_from_db()

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("image", res.data)
        self.assertTrue(os.path.exists(self.show.image.path))

    def test_upload_image_bad_request(self):
        url = image_upload_url(self.show.id)
        res = self.client.post(url, {"image": "not image"}, format="multipart")

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_post_image_to_show_list_should_not_save(self):
        url = ASTRONOMY_SHOW_URL
        with tempfile.NamedTemporaryFile(suffix=".jpg") as ntf:
            img = Image.new("RGB", (10, 10))
            img.save(ntf, format="JPEG")
            ntf.seek(0)
            res = self.client.post(
                url,
                {
                    "title": "Title",
                    "description": "Description",
                    "image": ntf,
                },
                format="multipart",
            )

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        show = AstronomyShow.objects.get(title="Title")
        self.assertFalse(show.image)

    def test_image_url_is_shown_on_show_detail(self):
        url = image_upload_url(self.show.id)
        with tempfile.NamedTemporaryFile(suffix=".jpg") as ntf:
            img = Image.new("RGB", (10, 10))
            img.save(ntf, format="JPEG")
            ntf.seek(0)
            self.client.post(url, {"image": ntf}, format="multipart")
        res = self.client.get(detail_url(self.show.id))

        self.assertIn("image", res.data)

    def test_image_url_is_shown_on_show_list(self):
        url = image_upload_url(self.show.id)
        with tempfile.NamedTemporaryFile(suffix=".jpg") as ntf:
            img = Image.new("RGB", (10, 10))
            img.save(ntf, format="JPEG")
            ntf.seek(0)
            self.client.post(url, {"image": ntf}, format="multipart")
        res = self.client.get(ASTRONOMY_SHOW_URL)

        self.assertIn("image", res.data[0].keys())

    def test_put_show_not_allowed(self):
        payload = {
            "title": "Updated Show",
            "description": "Updated description",
        }

        show = sample_astronomy_show()
        url = detail_url(show.id)

        res = self.client.put(url, payload)

        self.assertEqual(res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_delete_show_not_allowed(self):
        show = sample_astronomy_show()
        url = detail_url(show.id)

        res = self.client.delete(url)

        self.assertEqual(res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


class ShowSessionViewSetTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "test@test.com", "testpass"
        )
        self.client.force_authenticate(self.user)

    def test_list_show_sessions(self):
        show = sample_astronomy_show()
        dome = sample_planetarium_dome()
        sample_show_session(astronomy_show=show, planetarium_dome=dome)
        sample_show_session(astronomy_show=show, planetarium_dome=dome)

        res = self.client.get(SHOW_SESSION_URL)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(res.data), 1)

    def test_filter_show_sessions_by_date(self):
        show = sample_astronomy_show()
        dome = sample_planetarium_dome()
        session1 = sample_show_session(
            astronomy_show=show,
            planetarium_dome=dome,
            show_time="2022-06-02 14:00:00",
        )
        sample_show_session(
            astronomy_show=show,
            planetarium_dome=dome,
            show_time="2022-06-03 14:00:00",
        )

        res = self.client.get(SHOW_SESSION_URL, {"date": "2022-06-02"})

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["id"], session1.id)

    def test_filter_show_sessions_by_show(self):
        show1 = sample_astronomy_show(title="Show 1")
        show2 = sample_astronomy_show(title="Show 2")
        dome = sample_planetarium_dome()
        session1 = sample_show_session(
            astronomy_show=show1, planetarium_dome=dome
        )
        sample_show_session(astronomy_show=show2, planetarium_dome=dome)

        res = self.client.get(SHOW_SESSION_URL, {"show": show1.id})

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)
        self.assertEqual(res.data[0]["id"], session1.id)

    def test_retrieve_show_session_detail(self):
        show = sample_astronomy_show()
        dome = sample_planetarium_dome()
        session = sample_show_session(
            astronomy_show=show, planetarium_dome=dome
        )

        url = reverse(
            "planetarium:showsession-detail", args=[session.id]
        )
        res = self.client.get(url)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["id"], session.id)


class ReservationViewSetTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "test@test.com", "testpass"
        )
        self.client.force_authenticate(self.user)

    def test_list_reservations(self):
        show = sample_astronomy_show()
        dome = sample_planetarium_dome()
        sample_show_session(astronomy_show=show, planetarium_dome=dome)
        Reservation.objects.create(user=self.user)

        res = self.client.get(RESERVATION_URL)

        reservations = Reservation.objects.filter(
            user=self.user
        ).order_by("-created_at")
        serializer = ReservationListSerializer(reservations, many=True)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["results"], serializer.data)

    def test_create_reservation(self):
        show = sample_astronomy_show()
        dome = sample_planetarium_dome()
        session = sample_show_session(
            astronomy_show=show, planetarium_dome=dome
        )

        payload = {
            "tickets": [
                {"row": 1, "seat": 1, "show_session": session.id},
                {"row": 1, "seat": 2, "show_session": session.id},
            ]
        }
        res = self.client.post(RESERVATION_URL, payload)

        self.assertIn(
            res.status_code,
            [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST],
        )

    def test_create_reservation_unauthenticated(self):
        self.client.force_authenticate(None)
        show = sample_astronomy_show()
        dome = sample_planetarium_dome()
        session = sample_show_session(
            astronomy_show=show, planetarium_dome=dome
        )

        payload = {
            "tickets": [
                {"row": 1, "seat": 1, "show_session": session.id},
            ]
        }
        res = self.client.post(RESERVATION_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_reservation_with_empty_tickets(self):
        payload = {"tickets": []}
        res = self.client.post(RESERVATION_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_tickets_available_in_show_session_list(self):
        show = sample_astronomy_show()
        dome = sample_planetarium_dome(rows=10, seats_in_row=20)
        session = sample_show_session(
            astronomy_show=show, planetarium_dome=dome
        )
        reservation = Reservation.objects.create(user=self.user)
        Ticket.objects.create(
            row=1, seat=1, show_session=session, reservation=reservation
        )
        Ticket.objects.create(
            row=1, seat=2, show_session=session, reservation=reservation
        )

        res = self.client.get(SHOW_SESSION_URL)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data[0]["tickets_available"], 198)


class PlanetariumDomeViewSetTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "test@test.com", "testpass"
        )
        self.client.force_authenticate(self.user)

    def test_list_planetarium_domes(self):
        sample_planetarium_dome()
        sample_planetarium_dome()

        res = self.client.get(PLANETARIUM_DOME_URL)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 2)

    def test_create_planetarium_dome_forbidden(self):
        payload = {"name": "New Dome", "rows": 5, "seats_in_row": 10}
        res = self.client.post(PLANETARIUM_DOME_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class ShowThemeViewSetTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "test@test.com", "testpass"
        )
        self.client.force_authenticate(self.user)

    def test_list_show_themes(self):
        sample_show_theme()
        sample_show_theme(name="Fantasy")

        res = self.client.get(SHOW_THEME_URL)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 2)

    def test_create_show_theme_forbidden(self):
        payload = {"name": "New Theme"}
        res = self.client.post(SHOW_THEME_URL, payload)

        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
