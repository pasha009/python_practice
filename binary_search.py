

arr = [1, 2, 4, 5, 18, 40, 45, 50, 51, 80, 100]
n = len(arr)
target = 101

def binary_search(arr, left, right, condition):
    while left < right:
        mid = left + (right - left) // 2
        if condition(mid):
            right = mid
        else:
            left = mid + 1
    return left

def cond_find(i):
    return arr[i] == target

print(binary_search(arr, 0, n - 1, cond_find))

def sqrt(x):
    ss = [ i for i in range(x + 1) ]
    def cond_sqrt(i):
        return ss[i] * ss[i] >= x
    li = binary_search(ss, 0, x, cond_sqrt)
    return ss[li]


print(sqrt(65))
