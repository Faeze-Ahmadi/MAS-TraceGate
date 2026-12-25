
class BudgetExceededError(RuntimeError):
    pass


class Budget:
    def __init__(self, max_calls):
        if (
            isinstance(max_calls, bool)
            or not isinstance(max_calls, int)
            or max_calls < 1
        ):
            raise ValueError("max_calls must be a positive integer")

        self.max_calls = max_calls
        self.used_calls = 0
        self.usage = {}

    @property
    def remaining(self):
        return self.max_calls - self.used_calls

    @property
    def exhausted(self):
        return self.remaining == 0

    def consume(self, agent_name):
        if self.exhausted:
            raise BudgetExceededError("LLM call budget exhausted")

        self.used_calls += 1

        self.usage[agent_name] = (
            self.usage.get(agent_name, 0) + 1
        )

    def snapshot(self):
        return {
            "max_calls": self.max_calls,
            "used_calls": self.used_calls,
            "remaining": self.remaining,
            "exhausted": self.exhausted,
            "usage": dict(self.usage),
        }
