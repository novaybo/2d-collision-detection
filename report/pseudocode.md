# Pseudocode

## Brute force (referans)

```
function forEachBruteForce(shapes, onPair):
    count = 0
    for i from 0 to n - 1:
        for j from i + 1 to n - 1:
            if shapes[i].intersects(shapes[j]):
                onPair(i, j)
                count = count + 1
    return count
```

## Spatial hash (broad phase)

```
function forEachBroadPhase(shapes, cellSize, onPair):
    hash = empty grid with cellSize
    for i from 0 to n - 1:
        hash.insert(shapes[i].aabb(), i)

    stamps = array of n zeros
    stamp = 0
    count = 0

    for i from 0 to n - 1:
        stamp = stamp + 1
        box = shapes[i].aabb()

        for cx from cellX(box.minX) to cellX(box.maxX):
            for cy from cellY(box.minY) to cellY(box.maxY):
                bucket = hash.bucket(key(cx, cy))
                if bucket is empty: continue

                for j in bucket:
                    if j <= i: continue              # each unordered pair once
                    if stamps[j] == stamp: continue  # deduplicate cells
                    stamps[j] = stamp

                    if shapes[i].intersects(shapes[j]):
                        onPair(i, j)
                        count = count + 1
    return count
```

## Narrow phase

```
function circleCircle(a, b):
    dx = a.x - b.x
    dy = a.y - b.y
    r  = a.radius + b.radius
    return dx*dx + dy*dy <= r*r

function rectangleRectangle(a, b):
    return a.aabb().overlaps(b.aabb())

function circleRectangle(c, r):
    px = clamp(c.x, r.x - r.width/2,  r.x + r.width/2)
    py = clamp(c.y, r.y - r.height/2, r.y + r.height/2)
    dx = c.x - px
    dy = c.y - py
    return dx*dx + dy*dy <= c.radius*c.radius
```

## Double dispatch

```
Circle.intersects(other):    return other.intersectsCircle(this)
Rectangle.intersects(other): return other.intersectsRectangle(this)
```
