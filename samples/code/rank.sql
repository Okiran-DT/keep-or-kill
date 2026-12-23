SELECT id, title, seconds
FROM takes
WHERE public = 'yes'
ORDER BY seconds DESC, id ASC;
