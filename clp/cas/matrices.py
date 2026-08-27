from fractions import Fraction


class Matrix2:
    """
    2x2 matrix with exact fractional representation of rational numbers
    """

    def __init__(self, data: list[list[Fraction]]) -> None:
        # data stored in row-major order
        self.data: list[Fraction] = []
        if len(data) != 2 or not all(len(x) == 2 for x in data):
            raise ValueError
        for row in data:
            self.data.extend(row)

    def det(self) -> Fraction:
        """Returns the determinant of the matrix, as a Fraction."""
        a, b, c, d = self.data
        return a * d - b * c

    def inverse(self) -> "Matrix2":
        """Returns the determinant of the matrix, as a Matrix2."""
        a, b, c, d = self.data
        det = self.det()
        if det == 0:
            raise ValueError("Singular")
        inv = [[d, -b], [-c, a]]
        return Matrix2([[x / det for x in row] for row in inv])

    def left_mul_vec2(self, vec2: list[Fraction]) -> list[Fraction]:
        """
        Multiplies a vec2 on the left by the matrix, returning a list of Fractions.
        """
        if len(vec2) != 2 or not all(isinstance(x, Fraction) for x in vec2):
            raise ValueError("vec2 must be 2-long list of Fractions")
        a, b, c, d = self.data
        x, y = vec2
        return [a * x + b * y, c * x + d * y]


class Matrix3:
    """
    3x3 matrix with exact fractional representation of rational numbers
    """

    def __init__(self, data: list[list[Fraction]]) -> None:
        # data stored in row-major order
        self.data: list[Fraction] = []
        if len(data) != 3 or not all(len(x) == 3 for x in data):
            raise ValueError
        for row in data:
            self.data.extend(row)

    def det(self) -> Fraction:
        """Returns the determinant of the matrix, as a Fraction."""
        a, b, c, d, e, f, g, h, i = self.data
        return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)

    def inverse(self) -> "Matrix3":
        """Returns the determinant of the matrix, as a Matrix3."""
        a, b, c, d, e, f, g, h, i = self.data
        det = self.det()
        if det == 0:
            raise ValueError("Singular")

        inv = [
            [(e * i - f * h), -(b * i - c * h), (b * f - c * e)],
            [-(d * i - f * g), (a * i - c * g), -(a * f - c * d)],
            [(d * h - e * g), -(a * h - b * g), (a * e - b * d)],
        ]
        return Matrix3([[x / det for x in row] for row in inv])

    def left_mul_vec3(self, vec3: list[Fraction]) -> list[Fraction]:
        """
        Multiplies a vec3 on the left by the matrix, returning a list of Fractions.
        """
        if len(vec3) != 3 or not all(isinstance(x, Fraction) for x in vec3):
            raise ValueError("vec3 must be 3-long list of Fractions")
        a, b, c, d, e, f, g, h, i = self.data
        x, y, z = vec3
        return [
            (a * x + b * y + c * z),
            (d * x + e * y + f * z),
            (g * x + h * y + i * z),
        ]
