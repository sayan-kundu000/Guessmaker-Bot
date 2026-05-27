import g4f
import g4f.Provider

for provider_name in dir(g4f.Provider):
    provider = getattr(g4f.Provider, provider_name)
    if isinstance(provider, type) and hasattr(provider, 'working'):
        if provider.working:
            print(provider_name)
