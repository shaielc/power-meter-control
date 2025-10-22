import pyvisa


def create_resource_manager():
    """
    Create and return a PyVISA ResourceManager using pyvisa-py backend.

    Returns:
        pyvisa.ResourceManager: The resource manager instance
    """

    rm = pyvisa.ResourceManager('@py')
    return rm
