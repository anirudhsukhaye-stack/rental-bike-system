import os
if os.path.exists('database.db'):
    os.remove('database.db')
    print('Database deleted successfully.')
else:
    print('Database not found.')
