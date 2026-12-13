from locust import HttpUser, task, between


class Shopper(HttpUser):
    wait_time = between(1, 3)  # think time 1-3 giây

    @task(3)
    def list_products(self):
        self.client.get("/api/Products")

    @task(1)
    def search(self):
        self.client.get("/rest/products/search?q=apple", name="/rest/products/search")