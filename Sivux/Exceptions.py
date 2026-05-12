class UnknownImageFormatException(Exception):
    """ Exception: Unable to find the searched item """
    def __init__(self, event):
        Exception.__init__(self, str(event))

class ButtonCreateException(Exception):
    """ Exception: Unable to find the searched item """
    def __init__(self, event):
        Exception.__init__(self, str(event))

class CouldNotFindImageException(Exception):
    """ Exception: Unable to find the searched item """
    def __init__(self, event):
        Exception.__init__(self, str(event))

        