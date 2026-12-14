"""Immutable numeric parameter specifications; no image-dependent policies."""
from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite
from numbers import Integral

from src.validation import validate_finite_real


@dataclass(frozen=True)
class ParameterSpec:
    name: str
    kind: type
    default: int | float | None = None
    required: bool = True
    minimum: int | float | None = None
    maximum: int | float | None = None
    exclusive_minimum: bool = False
    exclusive_maximum: bool = False
    choices: tuple = ()
    description: str = ""

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.isidentifier():
            raise ValueError("Use a valid parameter name.")
        if self.kind is not int and self.kind is not float:
            raise TypeError("Parameter kind must be int or float.")
        if not isinstance(self.description, str):
            raise TypeError("Parameter description must be a string.")
        if any(type(v) is not bool for v in
               (self.required, self.exclusive_minimum, self.exclusive_maximum)):
            raise TypeError("Parameter policy flags must be boolean.")
        for bound in (self.minimum, self.maximum):
            if bound is not None:
                validate_finite_real(bound, name=self.name + " bound")
        if self.minimum is not None and self.maximum is not None:
            if self.minimum > self.maximum or (self.minimum == self.maximum
                    and (self.exclusive_minimum or self.exclusive_maximum)):
                raise ValueError("Parameter bounds describe an empty range.")
        object.__setattr__(self, "choices", tuple(self.choices))
        for choice in self.choices:
            self.validate(choice)
        if self.default is not None:
            object.__setattr__(self, "default", self.validate(self.default))

    def validate(self, value) -> int | float:
        if self.kind is int:
            if isinstance(value, bool) or not isinstance(value, Integral):
                raise TypeError(f"{self.name} must be an integer.")
            number = int(value)
        else:
            validate_finite_real(value, name=self.name)
            number = float(value)
            if not isfinite(number):
                raise ValueError(f"{self.name} must fit a finite Python float.")
        if self.minimum is not None and (number < self.minimum or
                (self.exclusive_minimum and number == self.minimum)):
            raise ValueError(f"{self.name} is below its allowed range.")
        if self.maximum is not None and (number > self.maximum or
                (self.exclusive_maximum and number == self.maximum)):
            raise ValueError(f"{self.name} is above its allowed range.")
        if self.choices and number not in self.choices:
            raise ValueError(f"{self.name} must be one of {self.choices}.")
        return number


def bind_parameters(specs: tuple[ParameterSpec, ...], supplied: Mapping | None = None) -> dict:
    """Snapshot supplied values and return validated scalar kwargs in schema order.

    None as a spec default means no default, not a nullable scalar. Missing
    optional values without defaults are omitted; an empty schema accepts {}.
    """
    if supplied is not None and not isinstance(supplied, Mapping):
        raise TypeError("Parameters must be a mapping.")
    values = {} if supplied is None else dict(supplied)
    names = [spec.name for spec in specs]
    if len(set(names)) != len(names):
        raise ValueError("Parameter names must be unique.")
    unknown = values.keys() - set(names)
    if unknown:
        raise ValueError("Unknown parameters: " + ", ".join(sorted(map(str, unknown))))
    result = {}
    for spec in specs:
        if spec.name in values:
            result[spec.name] = spec.validate(values[spec.name])
        elif spec.default is not None:
            result[spec.name] = spec.validate(spec.default)
        elif spec.required:
            raise ValueError(f"Missing required parameter: {spec.name}")
    return result
