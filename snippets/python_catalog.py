from __future__ import annotations

from snippets.common import source


PYTHON_EXAMPLES: dict[str, dict[str, str]] = {
    "srp": {
        "bad": source("""
            class Invoice:
                def __init__(self, amount):
                    self.amount = amount

                def calculate_total(self):
                    return self.amount * 1.18

                def render_html(self):
                    return f"<p>Total: {self.calculate_total()}</p>"

                def save_to_database(self):
                    print("saving invoice to database")

            invoice = Invoice(100)
            print(invoice.render_html())
            invoice.save_to_database()
        """),
        "good": source("""
            class Invoice:
                def __init__(self, amount):
                    self.amount = amount

            class InvoiceCalculator:
                def total(self, invoice):
                    return invoice.amount * 1.18

            class HtmlFormatter:
                def format(self, total):
                    return f"<p>Total: {total}</p>"

            class InvoiceRepository:
                def save(self, invoice):
                    print("saving invoice to database")

            invoice = Invoice(100)
            total = InvoiceCalculator().total(invoice)
            print(HtmlFormatter().format(total))
            InvoiceRepository().save(invoice)
        """),
    },
    "ocp": {
        "bad": source("""
            class Checkout:
                def total(self, amount, discount_type):
                    if discount_type == "fixed":
                        return amount - 5
                    if discount_type == "percentage":
                        return amount * 0.9
                    return amount

            checkout = Checkout()
            print(checkout.total(100, "percentage"))
        """),
        "good": source("""
            from abc import ABC, abstractmethod

            class DiscountPolicy(ABC):
                @abstractmethod
                def apply(self, amount): ...

            class FixedDiscount(DiscountPolicy):
                def apply(self, amount):
                    return amount - 5

            class PercentageDiscount(DiscountPolicy):
                def apply(self, amount):
                    return amount * 0.9

            class Checkout:
                def __init__(self, policy):
                    self.policy = policy

                def total(self, amount):
                    return self.policy.apply(amount)

            print(Checkout(PercentageDiscount()).total(100))
        """),
    },
    "lsp": {
        "bad": source("""
            class Bird:
                def fly(self):
                    return "flying"

            class Sparrow(Bird):
                pass

            class Penguin(Bird):
                def fly(self):
                    raise RuntimeError("penguins cannot fly")

            for bird in (Sparrow(), Penguin()):
                try:
                    print(bird.fly())
                except RuntimeError as error:
                    print("substitution failed:", error)
        """),
        "good": source("""
            class Bird:
                def move(self):
                    return "moving"

            class FlyingBird(Bird):
                def fly(self):
                    return "flying"

            class Sparrow(FlyingBird):
                pass

            class Penguin(Bird):
                def move(self):
                    return "swimming"

            print(Sparrow().fly())
            print(Penguin().move())
        """),
    },
    "isp": {
        "bad": source("""
            class Worker:
                def work(self):
                    raise NotImplementedError

                def eat(self):
                    raise NotImplementedError

            class Robot(Worker):
                def work(self):
                    return "robot working"

                def eat(self):
                    raise RuntimeError("robot cannot eat")

            robot = Robot()
            print(robot.work())
            try:
                robot.eat()
            except RuntimeError as error:
                print(error)
        """),
        "good": source("""
            class Workable:
                def work(self):
                    raise NotImplementedError

            class Eatable:
                def eat(self):
                    raise NotImplementedError

            class Robot(Workable):
                def work(self):
                    return "robot working"

            class Human(Workable, Eatable):
                def work(self):
                    return "human working"

                def eat(self):
                    return "human eating"

            print(Robot().work())
            print(Human().eat())
        """),
    },
    "dip": {
        "bad": source("""
            class MySqlRepository:
                def save(self, user):
                    print("saved to MySQL", user)

            class UserService:
                def __init__(self):
                    self.repository = MySqlRepository()

                def register(self, user):
                    self.repository.save(user)

            UserService().register("Madhu")
        """),
        "good": source("""
            from abc import ABC, abstractmethod

            class UserRepository(ABC):
                @abstractmethod
                def save(self, user): ...

            class MySqlRepository(UserRepository):
                def save(self, user):
                    print("saved to MySQL", user)

            class InMemoryRepository(UserRepository):
                def __init__(self):
                    self.values = []

                def save(self, user):
                    self.values.append(user)
                    print("saved in memory", user)

            class UserService:
                def __init__(self, repository):
                    self.repository = repository

                def register(self, user):
                    self.repository.save(user)

            UserService(MySqlRepository()).register("Madhu")
            UserService(InMemoryRepository()).register("TestUser")
        """),
    },
}


def python_example(principle_id: str, variant: str) -> str:
    return PYTHON_EXAMPLES[principle_id][variant]
