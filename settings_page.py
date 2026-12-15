# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""로컬 설정 창의 화면(HTML·CSS). 값과 요청 처리는 settings.py, 업데이트 상태는 updater.py.

모양은 유달리 디자인 시스템(project-manager DESIGN.md · core/web/static/app.css)의 토큰·부품을 그대로 옮긴 것이다.
문구도 웹의 상세 설정(settings/_stt_server.html)과 같게 둔다. 밖으로 나가는 요청(글꼴·그림)은 없다."""

import html

import settings

# 제목 글꼴 Jua(SIL OFL 1.1, licenses/OFL-1.1-Jua.txt)에서 이 화면의 제목 글자만 추린 woff2.
# 제목을 바꾸면 다시 만든다: fonts.googleapis.com/css2?family=Jua&text=<제목 글자 전부>
JUA = (
    "d09GMgABAAAAADIUABAAAAAAYjQAADG5AAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAG4EcHAwGYACCRAgaCYJzEQgKgbREgZYhC04AATYCJAOBGAQg"
    "BYJyByAMBxusUUWkZ7UXDyKqST1kqhYJmRes/vj155///ggZ5vapurfXowXUgfWFcGZFJL6n9iZ03H8l3Hxb97z9NJMGFqSk+MGQaZsZxw6UgJIM"
    "FTGLIL3Xk/T2JvhgSKafbIferCFYDJTA3z5d97ZD5Gb/O8DCFlh2YVkERBGwYUN7NAUERDuoCaIpaCwxFTWRmHaaauqRRFMqprRr1iTXftTcO037"
    "Z0y9bkyudJMzV5o+/9+c/zvAIINN8BBUQg8qCV7oDeLpUEyqQSx4mhQKqXCxdqXiqemdztM807nic0X880JE+/3m3eIu+YuiEjqliCaz0CEUb0Sa"
    "2IPn/3VVpnWlUR2tsdsypkBB5LR3bM6dOwl/Pak1R1/13KSl0vRC9WLVomqweqFnTG97DWXECICre5agx4AQQuaUKAkdhBuFjhMHWeQo8cl9yLY8"
    "aD8i7UXfCqb+t1TbB1uPe+LwJ5FrEskFI1O6IF2fDwiArghEPKRCk6MUPedOWjofPaFgyINCY860xfPR+SW9qhVI50VnKAeudMMaSuFCJuIRiWAQ"
    "aItC6moVWtcjYu+qd1B8hgQiGtFZvIcCBf2hon93QX90Qv9aPlxRgiTeo7NopEtubghQ5ABSDxWQKiUduvans8h4xFdHaV6KkN4fd5jvpBRnQR8t"
    "lalIxW95Nr4hdCeXAQiTrvQl5UXukIv+fUn6WYXE/mu2IBcqOoMiD2ZY4YQHxSg/jOY9zVebPzZ/blnY8qx1ML/pO+w757t5LvBc3Lnq822XLl26"
    "eoVeWXql4eqAq8Ov/r079z5/tFQIABR5O3nslO2u/pdDFWfFCXFcdIg20SqaS7s4pzkLnKFOP8duR7L9p7nINN1UbLJk/8j+lF2VNSW9NL049U/q"
    "/tSa1K6pSkpQTHvUnHDG553g+vD+WII5WIiV1UxP0e/hyCtI0vUW/02LtHN08ehNhNQanIhtHIUjfOgCecL4KA4SSWnRrEJGJkZxSJEcJNwvikOO"
    "pCYmB5mK9QCDVtJK69RKaqIzJ01lSpCJzpw0tVgPmFZpxFCGEn0WZSjV/ViuMWwWfR2bZhjpURzKeagsVhpwEp29cTi701z6XxSHGmmH74Ic7NG9"
    "OttYOIzlFhrD/PxoETvr0dnZwmF+hhHFoVG5H6VF62YNppdOS1p40+28g21KdJY7rIesghOMfbiWY6OrhLE8O3aif3lr4JP2iUIQ3bm8Btp1qwfH"
    "7luD5Mnv++TYaH553MdGj42eyI+euPeyNfDrSx955vh99+ZHR09c5nD1/8G5Sg2LPNp6MTb+c3fzf61fLV+8cy6rpg6bvYjjykV58CY8IM5aHvxJ"
    "nFoPXciXDX/+2oNDh14+9/m7/3RbdvbcBx544B7jnoJx+oqHpx48fvfVR1+YM4w/jH8w/MG4cd9R487xyy+798arbrzSMK69/vrbSkcuv/2uiUL2"
    "4SuMkVuMK8aP/ummk5dfZ5y80rh69KXnrjl10T8vuX3imidfODB88OVzD50zJyUghhBGUFSWUpZSllKWevhQratZb+ZKIYxBVuy0W0GqbW1reMrW"
    "z+n9Xm7KwcHnbp6gppzxzuaUZwnHcFYzl+I5Mr/6ybhotVrFfh9+Gsdqg8Hglu4gTS9z0xEn6WzkvOVitLezlUlW5xeyC5fJertdijebNQhZhFgx"
    "OmTaDTjGOtxTBz5LCWZnZ30KKb0Yah/6eW1rzEkRNg8SAJwGhAkKnSZlN31o2HPCMcTNjy2ylOdRCGcopR6k+qJebyswhFLKavSvJvOk15tHxEla"
    "ReVZyoOzs5DOUt8+3PRwyZT1umsupRNaE3mV5srKlF5pNolJmzK93bn7znY6Uu49uNa7NggKjBnAKRdEYCkC9sLDlM1O9cgxxvFgTIZmp78dz/rL"
    "G50ii6IIKYZcAhzY9wG+//XHc1JTM0JYPtLA2AwTRtApICHIcDVH59le5GYsHmvz68J0bNvbrKeA9B4UwpiW3w/FlCd5t9nMf/jT/RFDlR74cyXt"
    "9UacxYyz9cVOYad/e6Pf70N6htI8pb5v65grR/7zYwUknajvluKv89q3a4MBvci3dROHdVP+2S1nyr1eL+P0Vj8pBJ2Pzp49m+v3Z7yzZ1ZKWttc"
    "f/O3l2RPnMprmQhMx1KaYf0VReFBShldVgLWoaBTEAoxMXrPHPaN7biLsbSY63GzLgEHiEuIIRwHfLBSw4NvyNDU4FodkLIAv5yOwQAhhICFSwBx"
    "HMcQiFpRo1qFhzlcxnxHl5HArWRJ/ymCWfrzYIB5mv4IyA+9HmL9/k8v2IUo/gfimtNSmFJKbQ7rEPN2VjqGCAKGWGQgxhhDKkCs02nklAc1rVah"
    "3sf48ZDzAR7mbbqubVy0ioqhcxiLMPGNiG0uX6Mbe33EejtrgKzvppjz/c1ZYQJiSox5eJuZjbDvgbVfEBhMoHodYspCLEKuP28TvSr05XmBByH1"
    "6wNtv6Q11mpYBBL6fxTEMKXnB4QfGVJ42Ms7RCqam8xK15QEvMLXs9JJAoPDAYr2iqpZ9vwDLNVqcEE3xph3PVO6u5xSCBBjEUMsUNBUYoITpI55"
    "ezd9QwBjwnAS9KxDUPSulstJIWh4GhkspGB2OCiNV64V6BxWVB6mUzNPHepaeRsPwyGFlKU8Y5KDj5aGedsMAU6OyxBIMDR0UilIlQ1noab2+nfV"
    "+GBuYh6a2EYnXOAtt2AGmgFYcow1PwCkIAryLoJhxYrEXP5dirdCDKcgAoQAyTgI+eFFeBA22HijOyFNIpdNKQDAUh728twM54iTEYmV/zE9D8IZ"
    "FkWe5dVKOjYxpBu3uHdN3k/T9Q4DSzU8T1jb1023kgVpDxwg5ZfVO8/EMhLWUUSNEDwfNP1B06x8e9sF7sWuQp4aRFng8BgGM4QA4ARx7U+E1Oe/"
    "D9uSmDf643o32Cs2IG3acbsUc97GsNMPaestpZSCkCjqpscxHuZ8LHQzTlIgpmcNKaOQ7V4mtDnnvP8La4+FWTfjtAqstcOQdAHf5/w37rjpHE5I"
    "b1yH7TbWtVrNpjZTiHWs85hennpVWvWgV8tT8HDtMVnPiFSHmWke25wW0pSYa3uWX3f4QnQ7JqasVAgAmI9J13UM0UJDVKnIKw98O+7OeZWQXCNq"
    "ziSmJPABXTAnNQ5Die13DhMo6IzfGl7CvIupBxWEkDErWs6papVCqHzb72Ie2sNwyM1LFg9q29+MoH3e5vsP+5nSdV3g36YG1hAY5tyUYdaNRldG"
    "yCVZHHaf3bl8HJwSQsiw2HBN4pjEEtdKfHCdZ/UgnKXxZsBaRdU6X4s6RXXIy5w5cwbSKvjYEG6cx7Gtbf/DHKWWQs+yjm01vZVS3C5hRXez0XvF"
    "JdHys5nPOIWgg1jAAsSUEu8JJyvJUvZGU46yrxAQNxz7N3h6Q8aKUUNM/X2MoYCeR7Cx04jhrnwLEkI/sBBwu9GwblZeoUJtnuH4wmq1Bmtb6eu8"
    "jgl/RWXjdDgef0OwPYYQ65j3TLXqS8T0tceU8PS2jzHfNZdDyoA4JhASuq5qpgV7x9l3EHp5vxl0xqR0XZO4FQQ0Mdd4mMqEOxwXAToV3jPSvOdL"
    "9qM12y/FyW/MADwMQzP0J03DaaH3GfvnuAOAIABQ8o9BG+O4bTri4B7GgCmW0paK0JwMPereAA2Jz88wXHaFJFbmVRxL/YSE1LR3MCM5Lr7sxLxa"
    "aEcnVc6rrTTt5sdT2vd926/5MTf/PLecdetmfXvCXcq6SdCxPupfTpNkMUkMkRQEm+PoOKsQso4VbVzsN0tcYx5jSBWVn7D4cWHKigEIObWXtVei"
    "Ti74lqW4lCo1zZEkg3jDCjiAiOZfdc+CIabFx04lW4WgY6l6Rys/36I/nmpOeXm/ZuuuGS5lpT/73ar/+OOPE3LJdQoiihrWzGvYHwymZ6idJxxP"
    "N6yDad7lbRx23xM7rN9nQSyNDKu0BkXTa2fB9KMBfb+k2wnl7HI6InbbeDtYK4jAMLf3fG03B7fopq1L6qI2QzeV33jdXE9vknXXMYKvJqOvJmfS"
    "yZqRfPNslvKe5YNpzLvtscGl1pAakkwFDuszBlkkRPXpuqF9auOodwbSK/yVUrxZirtjkpvRdcpYuJ1105Heo98gt2Gpooqmw5ZHgXeHw5DautRd"
    "r8xn3XLGSVothIIW50PEdoqMndS7DCiEtJpFNmL+huaYouz2bF3SfHq4DORQlTPJ7yRWnCkMqQWRYiPNAYZxzF90ZNGQZjgWlqQqMupTatHD1JEV"
    "pQYZeyeYwVspo2DLnB7bmLdt7VmUMeFETYuxd75Mn7Wab36r0ylu9CEd3LE5uC4Mw/C0SJKgGHl+025+PqWbzdjWYb1ufnpX879T/ueld8Ol9DIp"
    "kTy9uPHTpBdkRJJJtgoTu7OV1fjsi33Dok8Uv8Aw23whL9NqtVGM2NpWxqksrY+F3c2VP4fr2U/TESIf2Ov3J7/a4ol4MBiMtdMTOj8VuTeYQO5C"
    "ppwR7+Pg9foWnPk0cj/r5LyaEH+g+BX/w+WN66N+75sRp1Jfvy5MB1//nYdme6KepumRSm+k3Ls0+ebaYG8y+ii3fLTah/SYX8v7fl4kb4uvS5q/"
    "lQy+kJd5Ka7la4OLaLVatbyGESSZjFPOOGUQEMYWFpbe4WOy7iO94+P6rFMUc4CYjE4jpqwvbS8tmbJiI2Lzl0MsajQstezvzreSxcUtGCSIKRRB"
    "NoHFitiG94ugzujh5OHszkXVKX+/E/xb3s66xBAiCAyEAKj0yrU8l7wop6o5WhSm881GaIbAXTgO0XiHOsQF1HbGvjTr2yXF1ACxDStqWKphja/d"
    "SwprDrMcWfpuNff5+ONNGyJMlB4mt+Cc25jvTkg3C1hniAid4NsgxfcAIfm2ZJmddmBR6nlxILVbKY1TBnQu3WiQjUoG2615mzzmvC4gwow711wo"
    "l+6czDwnp336NR33309rxv1o4aM2c3UL+D8Fx8uj6CIv75d4PJH1WdtrFW4iiIqELMwvECClK8Vxf9d0P/VlGh0MvOWcWj7SIuPaYiZJJCJOVfiw"
    "lW/rlZWm/ftw3RRBI+gXo43iCYbS8ktTgrVCsFaMNnLqv73ZOA64IsLKUvyP2/4mxlLjYX++bdZNWjuW6iBWAOH4HYRmuP5qhOHuue5/pbXWDkJB"
    "B/W7WjuBHoWItVrslIyx7u7zfZ7n9SjNlYRTdhhi/euj5Tz1+mWpWPB6fpUWOiUPsRKippF0RJTny4ZIggyqR2swp05PTI3Z+oc5WHLg3LkjL0LK"
    "A5bt7AtuXKDP9GrvK7HbIAHfmzzkWvKw8HJ6BGF++rV+p3SnVIDvbJdOsDrjbR+WtPsduorxIWjn2Z078Z2OX0aP081XMeyDZDR2uLnlAICa209K"
    "COHLV3bOZxxIbiIp5Vl3k7W8Y0fIOUl2OOYM23Yw2BwD88zKx8BxHN8JWg4CcFropPNn5+FT2unmZgmO48Vny5Km7HjQ4eNQsy+TmdKndjWhN+ly"
    "9KXugCMnQMtRRctRxaNHTv8htysAHMfKZ+5ZmBn6HYOaj0e1dJQ57s6XtR+iD104c0l+BBw4AgAGtR+C2g6dOcPkzzMtAF4FLQqfND8HGByGIAg/"
    "erCf9Kj0YOjOn2JJ8/e07RB0bMb+tv3fO0xmE+Q1wRiPX6s9VLG7594FigSQiDSXaOlMrTiJncI1WFohM2QQ88TiELE2c/F/20GJmRRBgKQu3OvZ"
    "XXFIW8vnYbBfWBj00dQCiZPJdQY3JTjO3A++f8axaK0zl3FKFnw0BYWFff/D7Td+SalPCatP+eWN24quaSk/Bcz1ixv/btdwt8rJWm5L9ZC7CoJp"
    "R5h9utG7Yi5SKswPr/iTyrLn/VasK65Oyt1gEnY8QOQbouf6Fr/67fz92nPMrCoJEOhhxirZdYTkYnDo0eJBe7fbRvDKfB82ahx0Kgbz4byMWigf"
    "2ic0a7UpIg7KwUHbso9/FyL9toHDxdkSHczFuTyMS8FcjI3AtE6iXWTyiM6uuZKjZgMK0HIuB+XwkCOtVnxads6qi2P39595PFwWIMiHDpEiIUvE"
    "JsgQQ1y+7sSI+/cfbieuTyv6GwgXQEuheQGA+qcjNnvojr8AJaA86PBWB1yEp6e8MvQtxeu3xX94Z7VM8afzcJjFT71m1xLxyZkV27El9mtfk0in"
    "rfOiJ2U6wsW5KWBZihl61UwETtGPNxdqXLNmxOZq3HmCp8Z+FUes/0i9TXf2+cBd3byUaiqcp4BpBU1b48xWCetJDmvjXbevs65rL2ip06y0PH4c"
    "+RbP5Pi3nmtwG7gGAiWmBQEtNeLXHmucEkZEoGGSGtOWD+rG6ybeEfisPdnLR5EJt9GoF/chAgQWcuUPr+Q+GLwcV0LTOjocTeHyOVhpROXsVnd/"
    "SdeAAXmH+Vp3MUbjjE6Kc66iXGTZ1VfFTlqbo436vVTEP+sPxXaCAUsgAhWnTlVl7VoANnCaBfX7KiM7/nq89KMR43z1qs80RnEmJy9cjMxIZQsC"
    "o9et3fW35t9j1lkoCRVB+cBITsddC6YvOLUx+qfStYpEuJJdW41Qe9bdkxv2rdk12rg/Y3nh5cAFgQuUxUcPS4w/b7p165/CZ56E+gBT7EGZeaFf"
    "ZsCwfdDG61pobItPqE0IyaaZUtr26pHdh110KkNnJ2oXJ2i2xDYMwLZBuzYUUu/C/fgzSRXJCTKm99tcA64YiILc/Qhed+Dj4yRrY85Kc0i5eYR5"
    "c2Cwt/67jN0RpCLZPxPwQyOEaOKmqQ+4lOBI9lTouRUjIyNwly2+VUKYbhT31T2/O8GB+UGaIIGYIgTEjCOt79MQ6b7xVQpZCKikVk/1OZz5+fN8"
    "ko2QbIBgHF3Y/bRqXbIjsJFvNjciJcqUmJjkEmUjajY3og5l8oybvTjcaaR3rYmQUghsR6TJoZs7u2xqn5svutRz0vPj29++CBIipFuNJM9MRsYm"
    "SKpcd7k41YBzQjEu7F9Smsgnqpoz83MgpYqKfzdERMf+O6g3IHAoIE1zat4T4Utn37r2hG17FkMGtVqAWm0CJYAkgNPEUqsztqqnIoafRsXweUWz"
    "0X14BY6TvDpyE/lDo5b2o8WKhR5reAcyiHBHETF3rOV9XITVTdSPX6qeq03ylxaQQkgjSoRZaATGRrBK+Zajhg7evkF7T3pxE7yelEbjeKYEY7hy"
    "WsOWkKE7zMe2jrxrLJNIUxguynFlpOPpyfk3UEbyyduVyRp/uQR9dmWX8umswBv2G/14sinDD3GB6sm33dkz/WFwkS0DprXOH2Af+3ugZKYKJJA4"
    "RryUTgjmCseSo4mBigqXloYB20n7SdnpLSbQlCY+zyB8qSpUbIdQgxkyBwok3U22up4vEshqQCW1eqrP4czPn+eTGayGac3vBn0nePA4um9unyBM"
    "RNRsxNnFMCGNOlqNDHTY8WiiXGaM/a2Bty90jcZfNFujrghq482io57MlzdeuaYpQiKYZX8+FJTzeR/scsoCUSSAJsBhJY3SWNXyrenPkL3dkkSc"
    "GYjEyLpo3kBd+SlTxZEMLyGdVaPdYjJ22I0Cu+g90KYbUAo3v/gfa94FhsG/33JqUxdhx/pEz+Lanm3QrtC7jp7l00oe6Rzd2OETBtkDnjxRkUEt"
    "QQfenRbOZ+spXCqLTtLWuAr/x53NrgmBQ2kaR2T+cCFV3onwiHJ+bOHUXoNLFtWY38Bw1ab2S/Nw5PdaFqrFewiqdfHmDm/JTYEikg6lnTdPG31w"
    "kCAxmKFY99/4MCSr8ty+wXHWNoXAgStTa6ovagmqfsFmBRcGOWCnlSOPWVpr32a+ImKiaetqk/0hWv4rbz+ajqNFdQl/V76Z3Ur4KZmnEghlKCm5"
    "27zNPkyUe+3vlEPlose/FzBRUgyl14TzBiXVRBsnhU6GQ1grCMi0SByMVwhiuf3lgjFfCxT6ySc0VlXs2VpPARpyAYGLJiInMzpdbk2QXjbNmwup"
    "+M+HVszQRYTj/CVAyCx2Ol87a2NflUQlc68B0sr5NYyB9RUGVbpKIuOykrw+fkh6dU62rJmXsijz6a9GG+IzpEoFBN9/wpDq0OqSHAGNuNncyCvx"
    "T46JSSrxb0TM5kbE4Z+ERZOqbRZIrTZBDogkoBITUKst0JagKeuy82SnCuLyUH+axYJgN5t5njR5zr1RBgRYPF/AYit6nEfaDWycjgt9qYACQ9i0"
    "VsLRdwg6Kl6qAqDlSKA5QwJ32nqhKEGKwzr6JEnvna4BLMAW42E8cDoo7dzl8KzMVxnyJNT5QlyRnRe481BAzdlYMUUIAvN2tv4oYrlvPkghCwEV"
    "0uppPIBLf74zH2Jx2YFagHPwKepKm8rGBsOffcrgi+Z4aiooEAI3w7YXgnQ/YeBXyRE2WKAicBaPx9UBQjli7JMhCBaK+OG6Hf3fMnC5y5PVAnfC"
    "3H6u5Dr71JKIKGNsR50Q1ZBjCQbmJkVNdj/xhOFNSHjZhZWP9nWezPehlHtsj8H0obR3I65HQwUhpOgHwOBsHo+rA9vRUMFU1rXYvWsDA3lcsYTN"
    "5XLMrFiWNKVckwup735ndcThikqLZXhlissouhv0xEjc3UvUvZzxqKJsnhLmwBw/EbJn99xNPmIuV2Kz2TeGZQlkuLqk1u9tQDA7tCWha3b2rXxR"
    "d5DWJVq+oaUSWgqT0UIVsKqCBFv3S3h1FD4S4EMRX7PXb1LBpIkl4mXnl11+cWhbq1UE8vj+aZ7qSysJatC2WcmFQS7YnPkvCqbKijxROU51k8Bi"
    "aUKdqpz4uBynqgmzWJowpyqnGundKHjMRJfb3vdDAFuFYJhsxwhXOp42zO3k2gQ8epzdsWT6dIO+a1wkgr3wrYTtIUuEt/4cOjXyTfozjPZCVfmX"
    "WUpIae9uf0RQf52fu8EE0xQ2WyfAEN3MkaZhcL9tLsxuSqbit2ewNBozq1ZMCcW1ZrZGY92W8KHD7op1xyFApJo8unZXjRYHDO4PiViEik2K4hJ3"
    "R44b9M0+/jjDjfj23VkkQRLCZA7O9fcj8LDWpz1HmrcvCxdJvRKGviGFvcbrv6xkMA4fwlmqU8GqJ8AKXf/jC5mFfr8PqMYXYUmlS9v/EgmH2rtW"
    "+EMLYHVZ2zh4tNqRLw2HsaWcIEOQPv4/nVzp7HmplPWiQvvIjgQ2S8cTwHyIL5xlaYoTAS+pQKA6t0MiheP8SKGQJ5SmitCp4NdiJ9YVnMntbcGG"
    "6Eibr4BhG7HoHZ8nM4GwjX1J0wv7bH4YWdfy1FoanxZ69eW4zT2GUAYUfid+viaDuPHnkFdwN7gt8oGt4XzDL29wZLDj+dP9GEQeWcGQD1eUZxca"
    "Vq8nvkybvJ1lif63+HPLdNufkOi9F9fmiF5vYHdILyZjIaVL2z8RC4cePSeWUuqO69mGxBAbrx/hewU5LKFYHZw5/S4YWv3FrHAYS5pec1td/MDW"
    "cL7hlzc4Mtjx/Ol+DCKPrGDIhyvKswsNq9cTX6ZN3s6yRP9b/Llluu1PSPTei2tzRK83sDukz18bGL3uVMl1/yXox/QTHCMG66QzapqGwJN1WWVq"
    "jhkAha2r/RFF/XUlpzQR80g2ReU41U0W+OboWCp+u2H88Lons1TXD9JH31zLbL63evQN5YVYKK5aiXHXXbr122R1eQgikyfPkbItSYtft716POvr"
    "gXfrDveeDTWEjXt9+rkk9hQ+uR72wob/srhAJYDWo9NC954fJn/MFkEb/ZrDm6WkqDIzrmWkeD5UCM1A6D7+hZtOMchREizi0IMK4IYi42UB3s6d"
    "cvBYNLr34iEZX8mekyeoX7P24r2ASkVkXluLhkIWr+W0fNn4iSGVOTf86b+Eko+tPj/c92vVd0EBTa+vbjkYlR4/4yp/7o5vbmaqZs5Ulcz65MJB"
    "nLKpT1U1Z+bnQMpZu4EJwFQ5N1NBx/47qDdkTP8bwZ2l8N0uD4Io5tQEeYE+ww5ZYiDU8OICinMMVP+NZfWfPNu6UZYQ0P6/WQENiVVtsZ1kHW/Q"
    "Vddj78a+bPr4PdTI4VUIAxbF4OKuiUWnyuY5gTlJDSCVirc3mFp7TJ2IvRXOZaKlkfNwrzQc6BnJRPk8eWwX4mpeVbV5eUpO8Nx0/0ARXhG8o8IR"
    "fynWxgOLeDIJHArYNbQDLhdiT3OmSfIRPwGQ+XGvS7YaV95DCFnxjgQ6DZZgkiqmU95QsjhblSrY7KneKLurMZnk5VbPF2d03enpLeqV4W86N8ox"
    "sVy0fOadarStSs5vONM7Y9GhA7a73IXFXIFIuhqeQ/U/p1FVhxcXHa4JDQO4oJ9lhVE7jE5t3/3jtbgVcB68sLJ8kaJ/1YlXflYvTEwMnuuLmCPr"
    "iR1sP7zvwZuLO+7DGUuuzVvsL09bE158YmxsvRapTeaiX8l+8z0ZW69Faut1mQtL3lpB1foYTBy4bDxocGeyDz3vZcMtxpclpw9ljVOjO9M8VwZG"
    "rzsD5Lr/EvS2FhtnDgbrpDNqmobA5KYyNScDAIWtq/0RQf11Jac0EatiK5ik/sPWmqQXSfnaxRXbxo1tsd7vC76V/nS3gl9WyivcWdKkyoay4Qxh"
    "54rQipQkXRGVZ6Fz+VmclnGrYMnLCfWnoRLZ1cX9JOyG+cIw9Sj2XdgfQ3ei5DKs+HWI8J+mHsW+C/tj6E6UXIYVd0kP9fh4X9R4FlLgxrMqUv7m"
    "wu4iuAAdLQ6uPjkZd8rCMXM21wsbOIK6rtm3mwLSqSxerlgJynLzRfO3FDxmvvq9/62CL2epp7GKdCkOZnpi7AK3O+rWbMd1m+D7mwomTSwRLzu/"
    "7PKLQ9tarSIwj++f5qm+tJKgBm2blVwY5IKOzAkUfJsnVuCPrOtBTaBYnnVgj7frOejZtLmwRCyW0exgsWzJ5Ogfr94Pf/SBe8PatCXvzu7aRxHN"
    "dUCiCqFjUIaH0FDpNzP/dAevHwuUCNEZt1fxcNF7K6ftXtOyw7G7Zs1vO0K+/0uR+dpemlPPc7qzASYvyEh+JdlxwkE3mmgHY+n23Jusue+Z/VL8"
    "Z3qCyDi7p4t+fcFzNcwn2hHG/oE35Pjq79i2fh07tUAEsjRIACIJSGRKi3+KG7tdQ2IqpAARSJSzL8y+/+v4LVw8N0npwcVT8catEC8AZZkPbDuY"
    "fqn6PbO6rDos8TwqZuquRv03dem9Ty5Vfzbnznv+u7Uwz1i8dHFO6ZqEI9srGwPjCw38iafH5mdHRMx4Z4ClVAeovg+rZVs02paG+jnukX5iaq9u"
    "oXQaWyqH2TiD0TekcLPx3i8NDMaR8/3Yqr0hqjFQC67/8Tk6h36/F3KMlWFJpWXnV5oRRFTU3uXyh7LZ8WVZO+8C6WpHvjQcxiwojHE5NrfdEP+f"
    "XKd09kz2jxR6onKc6iaBxdKEOlU58XE5ztD87/ifAeJx9oYnLwyMXo8iu1uwO8crsRRUpYnVz1yuWcMu0cw/OVCMdbda7nsWSz3RO9v73p07fI41"
    "OK4+mCbIbVrP2t0zO6x//SdaZRqp8unZjwaX3v99FdsbIGNdVr/x2TJt7q37e0nXiIEdwhFwglma5e5XtGuEJ0u81j/Fy5Xkkc/FYukbv77zwYkt"
    "x60t1pLnJacXPefcJzk8Y+hC28FlNsHuzI7M5dWNsyw7lt8JT/3P47COd/9upu688XhZ5dJzQ98gvz98feWJvuPTtpZTVKJihj74sTkEPSZDh5Pt"
    "i0nXkw752bPLS5U5dbFi6cQYWUrurfnKWnb7NjkxoSJFpP1RX+G5orbwdp3lF4trx3Uf93OPp4gCQRPGv0oYmd/3JBmqt9EhuDJZNI595/5j6I5S"
    "juIgQiLz7/dG+Zommyux5hFfeqcepyNcdJIY188wdcbiqgxQHISgUh49u9lFdBLfcPttSozEUJGXgxpJO5nVsaeI0oMVgQIifd3SDQO/frJnz8Lg"
    "YNFZaPOVW0nLRPSaxS95dye+XvcNTf+/x1NEATUk9wnS/YR+z5LPGjJZu4EpsxX09lUMX1J8+7Dsd2k4qp9pmalHRaQ9+b/Xj+5T+7DMhpYwHsmR"
    "psD3Ep2r7Q9ddqHOK22cQhcXvPtKD/kpmIg9PrdSnBy/jSV+GUp0UCeUcueujU+Hgr0cfSf+mLri6i/YOlI0Yh1sGamk6wMvO2o+PT/9kL2XH3PP"
    "kfnuxxBVecW3H09/4uX1v/HxOqlEAf/zroV+7n4fZlxRltuYJEURFSjJF3sfunu9pJ98LdVSVPODo9btQshvbbyeGx3XB0p/Hbdzdg+SO9vaRdg4"
    "023eqfxIZ1jYpxlNDlIHu6gYOyfvEE+vlmMqhfObpkvPD5fvkMkKGjIs2kurceHDQ8d3D+XMpEhTpFJXhmlTSks7qktufP+fpvNZFWkyuR0d7e/p"
    "L0spy5hrqPuzVvu9Vvvi6Nah16N8ndJlYzlZD0alSSobhyQ3u4TAgMDI0z9+MK6U+sLxU9VXAb6ucqNb7w8+ammAn4uKcgpyV85PTH9gjWhqnN0p"
    "i3AJcHAlZ1Tvhzra+Ib+ayXVhWqqv+svS5U7R7nKJI6/buC6zwHx93FJ8/1pIn96Dqj8lk9BepD+V4DHIQTBNp5DEMMhVEhMWmvIowb5q5B/PTkC"
    "hxzCoYbhoBYW69REwgPI/hWgeT4asqUg0SZSECQHySMSHuGgWqglCF2XvGET2eAYOeKCC+EERAEER8FEauSqVa7wRMFmBVQFxfcrhnNQZss+BR1z"
    "O4Luud2Bg3Xg7OgC38Cqgz+ODA4olnpkSTiMEQ4M4XBIZBoGH/V5Q4bMjn2o9jhKJKFIQJHDqzRBkKmZQ/KKPM4hBqNB9kf7Gd5s+GYEntbzsgOf"
    "XT6NBBTCNl4bQhdccMKJBGI1lpNIIoWURWVUNCuIhEMjubjPT0XhDeThc+TBplUlhxPyIEMeYpGHLLCTFgaYZJlTXOcp//zArq0cbEUOjXyJEdFi"
    "4hDBh5ykA7I0S6VyDiJ4Rp8ZblZt/k/nrAaRNvJREN4NV1SSjc6kCR544F15E8IPP5s9V3TS5tuUQ+8uFrbNwsLCwsLCwsLCwsLChuxEmWhPlEFB"
    "wSJFSi8EEvuLBPpAvlGJE4QxPGGkaMp41GotaNCG51WdgtisR7lBoS10o8B1l+sNJIsqORyQDF8kI5qRQRlN9DHOEba4xnP8/TKurSoKr/zyH396"
    "aLRVwkMB79uP9xb+gkoOeyjg85mgb50C6VCgFAo0QoFeKDAGBYxQYBMKXIUCT6DA36B4yUd8GQp8BMWBHBQMh2hphjxi4Hqvkwq04Foxgoi88LUV"
    "zkALjUEjR5e0BC0mthUmbElIwBYHdaA4TYyThBOSSIshu9Cyqkt84aKLFS2saiHQ3UNtZ8zp3HYWdIFz+JTDRJ7kKNxrCvM8iUNm3YpB+TROEzTT"
    "NwmPVBTTShOD9FV9ZPhJJgQJh+OEg+7vwnGvn5o5urYOHTp06NChQ4cOHTp06EJdrGMqWoxG3qBDPwl7GOADA6JgQDoMKIUBjTCgFwaMwQAjDNiE"
    "AVdhwBMY8DcY7jWG0FDIGfKTDYxT7FFR7YhYVeCIc+VMCDfcbGxqElRhgshT1EKsRV0o4bBC0kK8wsT5gs83gXnHtXBamx/uj0jLQhRGhVr6HJq1"
    "OY2czIpeJnuYpYGMmJSAwBFzJDUs15Ekj2PNI8IEMvnU9V7nXkCmocSXyMEoXXY0jRWFQKlKc4tbxKpesAS0qrUKRsyIer3kU1kj8TyCUSaSNswl"
    "6Qit38Sty7HBYVUonzNCiSgiMJHO2A5lFBVF0DY70d2gM+qkl157y14EGDDEi4Iu6ka8KS4+K+CEZ0mL4ZSeOpbren08/sbfeJNX9VXG29HbvOvf"
    "zbHqeVRfZXIHv7Xz2ZLwbd1FHiH4Le5IPbLCtHWPyITEuWJczcSVQlVJWFbAZZA7UNSDO/w3+m/1oiDMK4EuuYOeegmnUcvBnJHtUZgQAwwsLHmW"
    "DKyIlhenwVa0xRk9M2WuJGHc9/cVkFzC+CrglomEeeqW+K1bmlJkIVKossuOG7kQU9EUM2bG0JI1zCaZKE1GsLRai+CpF1zLXZVZF0Ea7NhFGLel"
    "RqW1QdAGq0aDA6I8b92gIOFhwsEXLgeL8iGPSegn4CCKWEHsZEDY4FPToIm+rUePHj169OhL/YgO6NGjR48+DZKYMGHChAkTJkyYMGHC1DZhwrRH"
    "fQmL3iQaaXUpaq/FslqrrDfT2qJeBO7qHtVI1mQ15h5NQJWvMgXNVVOtAY1kHIctHSQ1KO6u+BLp0KBBgwYNGjRo0KBBg6atQYMmMxYdMSbWojU2"
    "og2252w7lAwSFqrkIOLOUGK/EaltToqXemmvBhtHEY6JcJJuJftS5dKmyMWCKuRmRLmWK5cGe1Dz5fk6PabOC3FM2eZXjVAPzFfdAyWGMUjDgZAy"
    "EUPOgxiiNIqIs2mZ/4LSpTIm0+g8Jo6KflOKHZZ0iVWrwljxCbEwwZgUmHgiJmlHfV2MKcXZKXNSz6JLGcqrKY1JtiKi+GqH8LwsG/KSPCfMSYag"
    "nj2MjdRkoKCgoKCgoKCgoKCg2hRUSEFBK12Z4qquyzXSu+lOjLqtRo0aNWrUqFGjRo0aNWrU23IYYjjsEzjsI8RBDnK4uiyI528RiryXLYai2NP4"
    "W1DXwBfWN5laxTxbRfJfKF5oZ343iykjEh5VCH+huhzxopzSe7GLOhxVhiVzp/sLNw33pxo0zOOIEDrVWcekQQw2ma7WkTiF5Aj66eeu3s2jBDYy"
    "SthI17Js3mwjtVePaGWxCk4Vm6g2ybjc5GZ8l6luCUMe+AcSJzUoTpLxVAeS1/AsilEDzk74ihprfe1fkzVURJRGphYXdQxgLM6Ci/FFEj9l4ucE"
    "fY7Mb+9xXrypPAAlGQg4YwPLxVzeXbFyt8kraZtRH9qM0GyXFWM3POLChhc8R8Kj0N+dcQPbtUPu6e22VumNxYxmE9M6vd8syaErN7HejwXMlqJv"
    "TcLDOOc1j8Y8MXVbjBgxYsSIEWNp/O+AESPGthFjaLTGC7WNpbSWZYa27CLzSkeGZsg0y1Q92J9DKsMhYwbzEC3Dqk4QUWPU6fvCcd2BpifShGfl"
    "SShrKOwp0U86TSrpoNJXLqylJCxvKUN1c6y6SCCCCV02oMpIhmxxiyv+ShYveiTljH3uBkzcFytS635G9n4TpghjxIv+6o6HxTmu5yjXVzmeh+bh"
    "VZDi03TsLMLjU8il1wz+K+p9OCuDZaY8om9mK4taoapGEDTYfYFQjmdWZ3U5fkUsPuV3e0fgg/gDUrzCqh8E8Iv/hSehsNZLMKN8o9uzysFsn9ac"
    "bPPGk10qYWRftSAmbDWfUTHMOFQdIsTYZmOl84J5MZFGCqxtK1asWLFixYoVK1asWLGGVqz8Rf8ysvm6SaNeC/Q4noxmEh5anLzSvRdgb2lqzsJr"
    "W6yJ2XkMpRfFWnuNNdYcHBwcHBwcHBwcHBwcHBwcHBwcHBwcxGO21lIPKfVNvrxiqHuiiYMZM2bMmDFjxowZM2bMbTNmY85Vs2XpohOBBlTyNraw"
    "EdKsin2+fSndvbCijkWWGHagAtmXGXeQSioemmftG3p8e07mm0ZQbfaa0GgrSfpK5YKGhoaGhoaGhoaGhm7T0NBZDpxnGDbIv24W1M6rqgTRrVMo"
    "WrQODg4ODg4ODg4ODg4ODg4ODg4ODm0t2lJ7UrQcqA4Q2myk8Rck2ITGaVBkix4FpXNLg2PBsQ25tN5ZHlmmqJrLCNPenFr7Rd4Nt+g2KFDouV9o"
    "TXFXT6fzfNlvvSP0gndFkVGuVE5PLIlmmjvt07zg5ayePS66aW5HubKyneiwqsG0vOGSthikrcz783aiTndxdLJ6zjzrhRIOvyN9CPu71pFSrz9I"
    "SRMvi0UrtDWh06VdlKtAT900eyo4yT6u6lXS6zFFbwpzRxa9nWlqW+nnEF6qp3FGJt3flbdtedhT9lfI3vJ9SB3Uq5g5kJku3eDDggULFixYsGDB"
    "ggULlrbFwcHBoeTXoikt7ssuZKxyrDpGTlOZBZHfr6xbsUeul+1CXTPE1hUJdLGn2kO2ea0sqj04b2Y8adXIzRs4qo3d1zlBeKyjDlqpR9ZFJCqQ"
    "pB8rluRqqvJEMqx2CVea+wCtImq0pgeZa4NdiWfCGffjAayuRcIEC7UXk/E8SyehOApzVElJP8bKqLpCvN+CetGe976P8F3Px5cpjvHH30Zl7kJV"
    "nCDyfMNGNfp0rLm3od95joRHwaSqnsiqJ6Hgark1Urhdko6Tgw41JOsSND9dnZ5mSaNRiOgoWmP3ET9RwvRBbcmrArakQ2eb30gRglU2AkoQWxi6"
    "B1lxLNXKwnYfYkTCoxPyM9POtpF2TijCsHJpXz1d4rW9IY/nYWFn5GPxtb7KXRD5m0UKDc1bX8KjbHJtXz8k7BuR8FjGnhctdxYJUguUnEhO41qd"
    "gYjJiCB0s9BlhhBpdk+nVkBHt6O9wzLLLDs4ODg4ODg4ODg4ODg4ODg4OLSXWQ6Xj+hE6rWKWS9XI9wuOM7j6jEh5YfVb4X9/Fv/faz+j1WCMI4+"
    "L6oXhVPoB+Djcz4miUnr2X3ywjXWs6DNPfcnR7ntp78H+P+Tonq2JQ+vd5/v+ofuJ0YxrXLn1RZ5xvxacu/6m/6hP4hxDbVfhTR1T5u6JUMZSNUi"
    "aFMnZKhOMtQoGWqdDLVJutThJ6GESATVUkex1JEpxeSIKyFSR6AkESIakeJHrAySrL5xV1+4Sw4hErr/i4uXOhLEmxCJJVva9H9pQyScYKkjaJt6"
    "H3dhMXFazmUfQJr2h7sU6Rp7so6XHnLv0Uo8BpqLJzDEDcmafnqGhyj82O0JOW2hFA9xIQxzz5WonC3FQ9wIo6Tw+/35gJ1FFpmlinzyWcDEPA5m"
    "WcRsHguf7yR5zDCPjXz6aaOHLpYwkMsQFmw/isk/s/OMlfNH39IM0yRQSB4FFFD4e3cJG/b9tlQzSjfj9FE97lEeZPtHm5lhlrVLLW0y1AkUjfX5"
    "VJDACHYsJNBELwl0MUojCQxgdAYnFkzHjjayxCJ22cqFNQc7/56/fr6OYfpXvi2vd+SyAQ=="
)
CSS = """
@font-face{font-family:Jua;src:url(data:font/woff2;base64,%s) format('woff2')}
:root{color-scheme:light;
--c-bg:#F8F5EE;--c-surface:#FFFDF8;--c-soft:#EFE9DC;--c-line:#E2DFD4;--c-line-strong:#8A8677;--c-ink:#33372D;--c-muted:#64655A;
--c-accent:#A63E2E;--c-accent-soft:#F6E1D6;--c-on-accent:#FFFDF6;--c-yellow:#F5D575;
--c-success-soft:#DCE8D5;--c-warning:#84520A;--c-warning-soft:#FBEFCB;
--f-display:Jua,Pretendard,sans-serif;--f-body:Pretendard,-apple-system,'Apple SD Gothic Neo','Noto Sans KR',sans-serif;
--fs-xs:12px;--fs-sm:13px;--fs-md:14px;--fs-xl:20px;--fs-3xl:30px;
--sp-1:4px;--sp-2:8px;--sp-3:12px;--sp-4:16px;--sp-5:20px;--sp-6:24px;--sp-8:32px;--sp-10:40px;
--r-md:12px;--r-lg:18px;--r-pill:999px;--ctl-h:40px;--ctl-h-sm:36px;--dur-fast:180ms}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;
--c-bg:#1C1B18;--c-surface:#25231F;--c-soft:#302D27;--c-line:#484339;--c-line-strong:#928A7B;--c-ink:#F1EBDD;--c-muted:#BCB3A3;
--c-accent:#E99782;--c-accent-soft:#482E27;--c-on-accent:#2B1711;
--c-success-soft:#2C3528;--c-warning:#E7C183;--c-warning-soft:#3D3120}
h1::after{opacity:.35!important}}
@media(max-width:700px){:root{--ctl-h:44px;--ctl-h-sm:44px}}
*{box-sizing:border-box}
html{font:var(--fs-md)/1.55 var(--f-body);color:var(--c-ink);background:var(--c-bg);word-break:keep-all}
body{max-width:680px;margin:0 auto;padding:var(--sp-8) var(--sp-4) var(--sp-10)}
button,input,select{font:inherit;color:inherit}
p,h1,h2{margin:0}
h1,h2{font-family:var(--f-display);font-weight:400;letter-spacing:-.01em}
h1{font-size:var(--fs-3xl);line-height:1.25;position:relative;z-index:0}
h1::after{content:"";position:absolute;z-index:-1;left:-4px;right:-8px;bottom:2px;height:10px;background:var(--c-yellow);
border-radius:10px 4px 12px 6px;transform:rotate(-1deg);opacity:.85}
h2{font-size:var(--fs-xl);line-height:1.35}
:focus-visible{outline:3px solid var(--c-accent);outline-offset:2px}
.head{display:flex;align-items:center;gap:var(--sp-3);margin-bottom:var(--sp-5)}
.head img{width:40px;height:40px}
.row{display:flex;flex-wrap:wrap;align-items:center;gap:var(--sp-2) var(--sp-4)}
.grow{flex:1;min-width:200px}
section{display:flex;flex-direction:column;gap:var(--sp-3);padding:var(--sp-6) 0;border-top:1px solid var(--c-line)}
.status{padding:0 0 var(--sp-5);border:0}
.muted{color:var(--c-muted);font-size:var(--fs-xs);line-height:18px}
.notice{padding:14px 16px;border-radius:var(--r-lg);background:var(--c-success-soft);margin-bottom:var(--sp-5)}
.notice.warn{background:var(--c-warning-soft);color:var(--c-warning);margin:0}
.field{display:flex;flex-direction:column;gap:6px;color:var(--c-muted);font-size:var(--fs-sm);font-weight:600}
.input,.select{width:100%%;max-width:420px;height:var(--ctl-h);padding:0 14px;border:1px solid var(--c-line-strong);
border-radius:var(--r-md);background:var(--c-surface);color:var(--c-ink);font-size:var(--fs-md);font-weight:400}
.input:focus,.select:focus{outline:none;border-color:var(--c-accent);box-shadow:0 0 0 3px var(--c-accent-soft)}
.num{width:84px}
.check{display:flex;align-items:center;gap:var(--sp-2);min-height:44px;cursor:pointer}
input[type=checkbox]{flex:none;width:20px;height:20px;margin:0;accent-color:var(--c-accent)}
.gpu{display:flex;align-items:center;gap:var(--sp-4);margin-bottom:var(--sp-2)}
.gpu .check{flex:1;min-width:0}
.btn{display:inline-flex;align-items:center;height:var(--ctl-h);padding:0 18px;border:1px solid var(--c-line);
border-radius:var(--r-pill);background:var(--c-surface);font-weight:600;cursor:pointer;white-space:nowrap;
transition:background var(--dur-fast) ease}
.btn:hover{background:var(--c-soft)}
.btn.sm{height:var(--ctl-h-sm);padding:0 14px;font-size:var(--fs-sm)}
.btn.primary{background:var(--c-accent);border-color:var(--c-accent);color:var(--c-on-accent)}
.btn.primary:hover{background:color-mix(in srgb,var(--c-accent) 80%%,var(--c-ink))}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
""" % JUA
MESSAGES = {"saved": "설정을 저장했습니다. GPU와 성능 설정은 다음에 모델을 올릴 때부터 적용합니다.",
            "unload": "VRAM 해제를 요청했습니다. 진행 중인 작업이 끝나면 해제합니다.",
            "checked": "업데이트를 확인했습니다.",
            "update": "업데이트를 시작합니다. 진행 중인 작업이 끝나면 프로그램을 잠시 껐다가 다시 켭니다."}


def shell(title: str, body: str) -> str:
    from tray import ICON_PNG
    icon = f"data:image/png;base64,{ICON_PNG}"
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>{title}</title><link rel="icon" href="{icon}"><style>{CSS}</style></head><body>'
            f'<header class="head"><img src="{icon}" alt=""><h1>{title}</h1></header>{body}</body></html>')


def expired() -> str:
    return shell("주소가 만료되었습니다", "<p>알림 영역의 유달리 링크 메뉴에서 [설정]을 다시 열어 주세요.</p>")


def duration(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds}초"
    if seconds < 3600:
        return f"{seconds // 60}분"
    return f"{seconds // 3600}시간 {seconds % 3600 // 60}분"


def _options(pairs, current) -> str:
    return "".join(f'<option value="{v}"{" selected" if v == current else ""}>{label}</option>' for v, label in pairs)


def _check(name: str, on: bool, label: str) -> str:
    return f'<label class="check"><input type="checkbox" name="{name}"{" checked" if on else ""}><span>{label}</span></label>'


def _gpu_section(v: dict, all_g: list) -> str:
    if not all_g:
        return '<section><h2>GPU</h2><p>쓸 수 있는 GPU가 없습니다.</p></section>'
    chosen = v["gpus"] if v["gpus"] is not None else [g["index"] for g in all_g]
    rows = "".join(
        f'<div class="gpu"><label class="check"><input type="checkbox" name="gpu" value="{g["index"]}"'
        f'{" checked" if g["index"] in chosen else ""}><span>{g["index"]}번 · {html.escape(str(g["name"]))} · '
        f'{round(g["total_mb"] / 1024)}GB</span></label>'
        f'<input class="input num" type="number" name="prio_{g["index"]}" min="1" max="99" aria-label="{g["index"]}번 GPU 순서" '
        f'value="{chosen.index(g["index"]) + 1 if g["index"] in chosen else len(all_g)}"></div>' for g in all_g)
    modes = [("all", "고른 GPU 모두에 올려 함께 처리"), ("first", "첫 번째 GPU 하나만 사용")]
    return (f'<section><h2>GPU</h2><div><div class="field">사용할 GPU와 순서</div>{rows}'
            '<p class="muted">순서 숫자가 작은 GPU를 먼저 사용합니다. 하나도 고르지 않으면 모든 GPU를 사용합니다.</p></div>'
            f'<label class="field">GPU 사용 방식<select class="select" name="gpu_mode">{_options(modes, v["gpu_mode"])}</select></label>'
            f'{_check("cpu_fallback", v["cpu_fallback"], "GPU 메모리가 부족하면 CPU로 처리")}</section>')


def _update_section(token: str) -> tuple[str, str]:
    """(저장 폼 안의 구역, 폼 밖에 둘 빈 폼). 폼은 겹칠 수 없어 버튼이 form 속성으로 바깥 폼을 가리킨다."""
    import updater
    s = updater.status()
    lines = f'<p>프로그램 {html.escape(s["version"])} · {s["app"]}</p>' + (f'<p>유달리 스킬 · {s["skills"]}</p>' if s["skills"] else "")
    warn = f'<p class="notice warn" role="status">⚠ {html.escape(s["error"])}</p>' if s["error"] else ""
    auto = buttons = forms = ""
    if s["supported"]:
        auto = ('<input type="hidden" name="update_form" value="1">'
                + _check("auto_update", s["auto"], "새 버전이 나오면 작업이 없을 때 자동으로 업데이트"))
        buttons = '<button class="btn sm" form="check">업데이트 확인</button>'
        if s["available"]:
            buttons += '<button class="btn sm" form="update">지금 업데이트</button>'
        forms = "".join(f'<form id="{a}" method="post" action="/{a}"><input type="hidden" name="t" value="{token}"></form>'
                        for a in ("check", "update"))
    return (f'<section><h2>업데이트</h2>{warn}<div class="row"><div class="grow">{lines}</div>{buttons}</div>{auto}</section>'), forms


def page(msg: str, token: str) -> str:
    import server
    v = settings.values
    model, idle = server.current.get("id"), server.idle_s()
    name = html.escape(server.meta(model)["display_name"]) if model else ""
    status = f"VRAM에 올린 모델: <b>{name}</b>" if model else "VRAM에 올린 모델이 없습니다."
    if idle is not None:
        status += " · 작업 중입니다." if idle == 0 else f" · 마지막 작업 뒤 {duration(idle)} 지났습니다."
    note = f'<p class="notice" role="status">{MESSAGES[msg]}</p>' if msg in MESSAGES else ""
    update, forms = _update_section(token)
    idles = [(m, f"작업 없이 {m}분 지나면 해제" if m else "해제하지 않음") for m in settings.IDLE_MINUTES]
    profiles = [("accuracy", "정확성 우선"), ("balanced", "균형"), ("throughput", "처리량 우선")]
    return shell("유달리 링크 설정", f"""{note}
<section class="status"><div class="row"><div class="grow"><p>{status}</p>
<p class="muted">진행 중인 전사가 있으면 끝난 뒤 해제합니다.</p></div>
<form method="post" action="/unload"><input type="hidden" name="t" value="{token}"><button class="btn sm">지금 VRAM 해제</button></form>
</div></section>
<form method="post" action="/save"><input type="hidden" name="t" value="{token}">
{_gpu_section(v, server.all_gpus())}
<section><h2>VRAM 자동 해제</h2><select class="select" name="idle_unload_min" aria-label="VRAM 자동 해제">{_options(idles, v["idle_unload_min"])}</select></section>
<section><h2>성능</h2>
<label class="field">전사 우선순위<select class="select" name="profile">{_options(profiles, v["profile"])}</select></label>
<label class="field">동시 처리 수<input class="input num" type="number" name="concurrency" min="1" max="32" placeholder="자동" value="{v["concurrency"] or ""}"></label>
<p class="muted">비워 두면 PC가 자동으로 정합니다.</p></section>
<section><h2>AI 작업</h2>{_check("codex", v["codex"], "Codex AI 작업 받기")}</section>
{update}
<section><div><button class="btn primary">설정 저장</button></div>
<p class="muted">유달리의 '내 PC 연결' 화면에서도 같은 설정을 바꿀 수 있습니다(자동 업데이트 제외). 나중에 바꾼 쪽을 적용합니다.</p></section>
</form>{forms}""")
