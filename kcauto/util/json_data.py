import json
import os
from abc import ABC


class JsonData(ABC):
    """kcauto json helper module."""

    @classmethod
    def create_path(cls, path):
        """Helper method for generating OS-friendly path from kcauto-style
        path.

        Args:
            path (str): kcauto-style path.

        Returns:
            str: OS-friendly path
        """
        return os.path.join(*path.split("|"))

    @classmethod
    def dump_json(cls, data, path, pretty=False):
        """Method for serializing an object into a json file.
           file is first written to a temp file and then renamed to the target path to prevent data loss in case of an error during writing.

        Args:
            data (object): object to serialize.
            path (str): kcauto-style path.
            pretty (bool, optional): flag for pretty-printing the dumped file.
                Defaults to False.
        """
        json_path = cls.create_path(path)
        temp_path = json_path + ".tmp"
        os.makedirs(os.path.dirname(json_path), exist_ok=True)
        with open(temp_path, "w", encoding="utf-8") as json_file:
            if not pretty:
                json.dump(data, json_file, ensure_ascii=False)
            else:
                json.dump(data, json_file, ensure_ascii=False, indent=2)
        os.replace(temp_path, json_path)

    @classmethod
    def load_json(cls, path):
        """Method for deserializing a json file.

        Args:
            path (str): kcauto-style path to json file.

        Returns:
            object: deserialized object.
        """
        json_path = cls.create_path(path)
        with open(json_path, encoding="utf-8") as json_file:
            data = json.load(json_file)
        return data

    @classmethod
    def load_or_create(cls, path, template_path=None):
        """Load a user's json file; when it does not exist, create it from a template first.

        The template is copied as it is (formatting included), so the user gets a file that is
        pleasant to edit, and an existing file is never overwritten. Official updates only touch
        the template.

        Args:
            path (str): kcauto-style path to the user's json file.
            template_path (str, optional): kcauto-style path to the template.
                Defaults to ``template|`` followed by ``path``.

        Returns:
            tuple: (deserialized object, True if the file was created from the template).

        Raises:
            FileNotFoundError: neither the file nor the template exists (nothing is created).
        """
        if template_path is None:
            template_path = "template|" + path

        try:
            return cls.load_json(path), False
        except FileNotFoundError:
            pass

        # Read the template first: when it is missing nothing is created.
        with open(cls.create_path(template_path), "rb") as template_file:
            content = template_file.read()

        json_path = cls.create_path(path)
        temp_path = json_path + ".tmp"
        os.makedirs(os.path.dirname(json_path) or ".", exist_ok=True)
        with open(temp_path, "wb") as temp_file:
            temp_file.write(content)
        os.replace(temp_path, json_path)
        return cls.load_json(path), True

    @classmethod
    def print_json(cls, data):
        """Method for serializing an object into a json string.

        Args:
            data (object): object to serialize.

        Returns:
            str: serialized json string.
        """
        pretty_json = json.dumps(data, ensure_ascii=False, indent=2)
        return pretty_json

    @classmethod
    def load_json_str(cls, json_str):
        """Method for deserializing a json string.

        Args:
            json_str (str): json string representation.

        Returns:
            object: deserialized object.
        """
        return json.loads(json_str)

    @classmethod
    def has_str(cls, lst):
        """Method to check if a list contains any string.

        Args:
            lst: list to check

        Returns:
            bool
        """
        for item in lst:
            if isinstance(item, str):
                return True
        return False
