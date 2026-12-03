import yaml
def carga(txt):
    return yaml.load(txt, Loader=yaml.SafeLoader)
