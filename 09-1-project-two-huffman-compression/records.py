"""
Data set handling for ANI's pipe-delimited files.

Format: header row, then one record per line:
    index|value|clen|ws|data|validation
where data is a space-separated list of words and validation is the
SHA-256 of "index|value|clen|ws|data".

Records are held in a list of Record objects (list index == record index),
which keeps file order, allows O(1) access by index, and lets the data set
be serialized back to exactly the original text.
"""
import hashlib


class Record:
    __slots__ = ("index", "value", "clen", "ws", "data", "validation")

    def __init__(self, index, value, clen, ws, data, validation):
        self.index, self.value, self.clen, self.ws = index, value, clen, ws
        self.data, self.validation = data, validation        # data: list of words

    @classmethod
    def from_line(cls, line):
        fields = line.split("|")
        if len(fields) != 6:
            raise ValueError(f"expected 6 fields, found {len(fields)}")
        index, value, clen, ws, data, validation = fields
        return cls(int(index), int(value), int(clen), int(ws), data.split(" "), validation)

    def data_text(self):
        return " ".join(self.data)

    def to_line(self):
        return "|".join((str(self.index), str(self.value), str(self.clen),
                         str(self.ws), self.data_text(), self.validation))

    def problems(self):
        """Return a list of integrity problems (empty when the record is valid)."""
        issues, text = [], self.data_text()
        if len(text) != self.clen:
            issues.append("clen mismatch")
        if text.count(" ") != self.ws:
            issues.append("ws mismatch")
        signed = "|".join((str(self.index), str(self.value), str(self.clen), str(self.ws), text))
        if hashlib.sha256(signed.encode("utf-8")).hexdigest() != self.validation:
            issues.append("SHA-256 mismatch")
        return issues


class DataSet:
    """The header plus an ordered list of Record objects."""

    def __init__(self, header, records):
        self.header, self.records = header, records

    def __len__(self):
        return len(self.records)

    def __getitem__(self, i):
        return self.records[i]

    @classmethod
    def from_text(cls, text):
        lines = text.split("\n")
        if lines and lines[-1] == "":
            lines.pop()                    # trailing newline
        header, records = lines[0], []
        for n, line in enumerate(lines[1:], start=2):
            try:
                records.append(Record.from_line(line))
            except ValueError as exc:
                raise ValueError(f"line {n}: {exc}") from None
        return cls(header, records)

    def to_text(self):
        return self.header + "\n" + "\n".join(r.to_line() for r in self.records) + "\n"

    def validate(self):
        """Return (number_of_valid_records, list_of_(index, problems))."""
        bad = [(r.index, p) for r in self.records if (p := r.problems())]
        return len(self.records) - len(bad), bad


def read_dataset(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return DataSet.from_text(f.read())


def write_dataset(dataset, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(dataset.to_text())
