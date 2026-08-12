from locust import HttpUser, between, task


class FastAPIUser(HttpUser):

    wait_time = between(1, 3)

    @task
    def health_check(self):
        self.client.get(
            "/api/v1/health"
        )