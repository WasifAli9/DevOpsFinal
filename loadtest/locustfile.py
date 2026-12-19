from locust import HttpUser, task, between


class CampusMartUser(HttpUser):
    wait_time = between(0.2, 0.8)

    @task(5)
    def view_products(self):
        self.client.get("/api/products")

    @task(2)
    def open_home(self):
        self.client.get("/")

    @task(1)
    def login(self):
        self.client.post(
            "/api/users/login",
            json={"username": "student", "password": "student123"},
        )
