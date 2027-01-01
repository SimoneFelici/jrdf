# jrdf - Just rename the damn files

Utility that renames the Movies/Shows filenames using Jellyfin's structure.

# Install

Suggested:

```bash
uv tool install jrdf
```

or from source:

```bash
git clone https://github.com/SimoneFelici/jrdf
cd jrdf
uv tool install .
```

# Usage

```bash
jrdf -h
```

## Movies

```bash
jrdf -M folders
```

## TV Shows

```bash
jrdf -T folders
```

## Dry Run

```bash
jrdf -M/-T folders -d
```
