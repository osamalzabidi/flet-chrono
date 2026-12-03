from enum import Enum


class CountdownState(Enum):

    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    DONE = "done"
