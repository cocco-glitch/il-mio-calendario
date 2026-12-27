import os
if os.environ.get('EXE'):
    from playwright.sync_api._generated import BrowserType
    for n in ('launch', 'launch_persistent_context'):
        def f(o): return lambda self, *a, **k: o(self, *a, **{'executable_path': os.environ['EXE'], **k})
        setattr(BrowserType, n, f(getattr(BrowserType, n)))
