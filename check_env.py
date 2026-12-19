import config
for k in ["GOOGLE_API_KEY","TAVILY_API_KEY","SUPABASE_URL","SUPABASE_ANON_KEY","DATABASE_URL"]:
    print(("OK     " if config.get(k) else "FALTA  ") + k)
