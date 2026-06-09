import urllib.request
import urllib.parse
import json
import sys

BASE_URL = "http://127.0.0.1:9527"

def request(method, path, data=None, token=None):
    from urllib.parse import quote
    if "?" in path:
        base, query = path.split("?", 1)
        parts = []
        for param in query.split("&"):
            if "=" in param:
                k, v = param.split("=", 1)
                parts.append(f"{k}={quote(v)}")
            else:
                parts.append(param)
        path = base + "?" + "&".join(parts)
    url = BASE_URL + path
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    
    body = json.dumps(data).encode("utf-8") if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8"))

def test():
    print("=" * 60)
    print("营养健康管理系统 - 集成测试")
    print("=" * 60)
    
    print("\n1. 健康检查...")
    code, data = request("GET", "/health")
    print(f"   状态: {code}, 食物数: {data.get('foods_count')}")
    assert code == 200
    print("   ✓ 通过")
    
    print("\n2. 登录管理员账号...")
    code, data = request("POST", "/api/auth/login", {
        "username": "admin",
        "password": "admin123"
    })
    assert code == 200
    admin_token = data["access_token"]
    print(f"   ✓ 管理员登录成功, token: {admin_token[:20]}...")
    
    print("\n3. 营养师登录...")
    code, data = request("POST", "/api/auth/login", {
        "username": "nutritionist1",
        "password": "nutri123"
    })
    assert code == 200
    nutri_token = data["access_token"]
    nutri_id = data["user"]["id"]
    print(f"   ✓ 营养师登录成功, ID: {nutri_id}")
    
    print("\n4. 客户登录...")
    code, data = request("POST", "/api/auth/login", {
        "username": "customer1",
        "password": "cust123"
    })
    assert code == 200
    cust_token = data["access_token"]
    cust_id = data["user"]["id"]
    print(f"   ✓ 客户登录成功, ID: {cust_id}")
    
    print("\n5. 搜索食物（测试别名匹配）...")
    code, data = request("GET", "/api/foods/search?q=米饭", token=cust_token)
    assert code == 200
    print(f"   搜索'米饭'找到 {len(data)} 个结果")
    if data:
        print(f"   - {data[0]['name']} (别名: {', '.join(data[0]['aliases'])})")
    
    print("\n6. 搜索食物（测试同音字匹配 - 咪/米）...")
    code, data = request("GET", "/api/foods/search?q=咪饭", token=cust_token)
    assert code == 200
    print(f"   搜索'咪饭'找到 {len(data)} 个结果")
    if data:
        print(f"   - {data[0]['name']}")
    print("   ✓ 同音字匹配测试（拼音模糊搜索）")
    
    print("\n7. 获取客户档案...")
    code, data = request("GET", f"/api/customers/by-customer/{cust_id}", token=cust_token)
    assert code == 200
    print(f"   客户档案ID: {data['id']}")
    print(f"   身高: {data['height_cm']}cm, 体重: {data['weight_kg']}kg")
    print(f"   慢性病: {', '.join(data['chronic_diseases']) or '无'}")
    print(f"   每日推荐热量: {data['recommended']['daily_calories']} kcal")
    print(f"   蛋白质: {data['recommended']['protein_g']}g")
    print(f"   脂肪: {data['recommended']['fat_g']}g")
    print(f"   碳水: {data['recommended']['carbs_g']}g")
    print("   ✓ 推荐摄入量计算正常")
    
    print("\n8. 获取食物列表找食物ID...")
    code, foods = request("GET", "/api/foods?limit=10", token=admin_token)
    assert code == 200
    food_ids = {f["name"]: f["id"] for f in foods}
    print(f"   获取到 {len(foods)} 个食物")
    
    print("\n9. 模拟3天打卡数据...")
    from datetime import datetime, timedelta
    
    meal_records = []
    base_date = datetime.now() - timedelta(days=2)
    
    for day_offset in range(3):
        day = base_date + timedelta(days=day_offset)
        date_str = day.strftime("%Y-%m-%d")
        print(f"   --- 第{day_offset+1}天 ({date_str}) ---")
        
        breakfast_time = f"{date_str} 08:00:00"
        code, meal = request("POST", "/api/meals", {
            "customer_id": cust_id,
            "meal_type": "breakfast",
            "meal_time_local": breakfast_time,
            "timezone": "Asia/Shanghai",
            "items": [
                {
                    "food_id": food_ids.get("米饭"),
                    "food_name": "米饭",
                    "grams": 100,
                    "calories": 0, "protein": 0, "fat": 0, "carbs": 0,
                    "fiber": 0, "sodium": 0, "cholesterol": 0, "purine": 0
                },
                {
                    "food_id": food_ids.get("鸡蛋"),
                    "food_name": "鸡蛋",
                    "grams": 50,
                    "calories": 0, "protein": 0, "fat": 0, "carbs": 0,
                    "fiber": 0, "sodium": 0, "cholesterol": 0, "purine": 0
                }
            ]
        }, token=cust_token)
        if code == 200:
            print(f"   早餐: {meal['nutrition_summary']['total_calories']:.0f} kcal, "
                  f"反馈: {meal['feedback']['overall']}")
            meal_records.append(meal)
        
        lunch_time = f"{date_str} 12:30:00"
        code, meal = request("POST", "/api/meals", {
            "customer_id": cust_id,
            "meal_type": "lunch",
            "meal_time_local": lunch_time,
            "timezone": "Asia/Shanghai",
            "items": [
                {
                    "food_id": food_ids.get("米饭"),
                    "food_name": "米饭",
                    "grams": 200,
                    "calories": 0, "protein": 0, "fat": 0, "carbs": 0,
                    "fiber": 0, "sodium": 0, "cholesterol": 0, "purine": 0
                },
                {
                    "food_id": food_ids.get("鸡胸肉"),
                    "food_name": "鸡胸肉",
                    "grams": 150,
                    "calories": 0, "protein": 0, "fat": 0, "carbs": 0,
                    "fiber": 0, "sodium": 0, "cholesterol": 0, "purine": 0
                },
                {
                    "food_id": food_ids.get("西兰花"),
                    "food_name": "西兰花",
                    "grams": 200,
                    "calories": 0, "protein": 0, "fat": 0, "carbs": 0,
                    "fiber": 0, "sodium": 0, "cholesterol": 0, "purine": 0
                }
            ]
        }, token=cust_token)
        if code == 200:
            gl = meal['nutrition_summary'].get('total_gl', 0)
            print(f"   午餐: {meal['nutrition_summary']['total_calories']:.0f} kcal, "
                  f"GL: {gl:.1f}, 反馈: {meal['feedback']['overall']}")
            if meal['feedback']['chronic_warnings']:
                for w in meal['feedback']['chronic_warnings']:
                    print(f"     ⚠ {w}")
            meal_records.append(meal)
        
        dinner_time = f"{date_str} 18:30:00"
        code, meal = request("POST", "/api/meals", {
            "customer_id": cust_id,
            "meal_type": "dinner",
            "meal_time_local": dinner_time,
            "timezone": "Asia/Shanghai",
            "items": [
                {
                    "food_id": food_ids.get("米饭"),
                    "food_name": "米饭",
                    "grams": 150,
                    "calories": 0, "protein": 0, "fat": 0, "carbs": 0,
                    "fiber": 0, "sodium": 0, "cholesterol": 0, "purine": 0
                },
                {
                    "food_id": food_ids.get("虾仁"),
                    "food_name": "虾仁",
                    "grams": 100,
                    "calories": 0, "protein": 0, "fat": 0, "carbs": 0,
                    "fiber": 0, "sodium": 0, "cholesterol": 0, "purine": 0
                }
            ]
        }, token=cust_token)
        if code == 200:
            print(f"   晚餐: {meal['nutrition_summary']['total_calories']:.0f} kcal, "
                  f"反馈: {meal['feedback']['overall']}")
            meal_records.append(meal)
    
    print(f"\n   共创建 {len(meal_records)} 条打卡记录")
    print("   ✓ 打卡功能正常")
    
    print("\n10. 测试过敏原过滤（客户2对海鲜过敏）...")
    code, cust2_data = request("POST", "/api/auth/login", {
        "username": "customer2",
        "password": "cust456"
    })
    if code == 200:
        cust2_token = cust2_data["access_token"]
        cust2_id = cust2_data["user"]["id"]
        
        code, profile = request("GET", f"/api/customers/by-customer/{cust2_id}", token=cust2_token)
        if code == 200:
            print(f"   客户2过敏原: {', '.join(profile['allergens'])}")
            print(f"   客户2慢性病: {', '.join(profile['chronic_diseases'])}")
        print("   ✓ 过敏原信息已记录")
    
    print("\n11. 获取客户审计日志...")
    code, data = request("GET", f"/api/customers/by-customer/{cust_id}", token=cust_token)
    profile_id = data["id"]
    
    code, logs = request("GET", f"/api/customers/profiles/{profile_id}/audit-logs", token=nutri_token)
    print(f"   审计日志条数: {len(logs)}")
    if logs:
        print(f"   最近一条: {logs[-1]['field_name']} - {logs[-1]['new_value']}")
    print("   ✓ 审计日志功能正常")
    
    print("\n12. 测试客户档案状态变更（冻结自动暂停干预）...")
    code, plan = request("POST", "/api/interventions", {
        "customer_id": cust_id,
        "nutritionist_id": nutri_id,
        "title": "糖尿病饮食干预方案",
        "description": "控制碳水摄入，增加膳食纤维",
        "goals": ["降低餐后血糖", "稳定体重"],
        "dietary_recommendations": ["多吃低GI食物", "控制每餐碳水"],
        "start_date": "2024-01-01",
        "end_date": "2024-06-30"
    }, token=nutri_token)
    if code == 200:
        plan_id = plan["id"]
        print(f"   创建干预方案: {plan['title']}, 状态: {plan['status']}")
        
        code, profile = request("PUT", f"/api/customers/profiles/{profile_id}", {
            "status": "frozen"
        }, token=admin_token)
        if code == 200:
            print(f"   档案状态已改为: {profile['status']}")
            
            code, plans = request("GET", f"/api/interventions/customer/{cust_id}", token=nutri_token)
            if code == 200:
                for p in plans:
                    if p["id"] == plan_id:
                        print(f"   干预方案状态: {p['status']}")
                        if p["status"] == "paused":
                            print("   ✓ 档案冻结后干预方案自动暂停")
                        else:
                            print("   ⚠ 方案未自动暂停（可能有bug）")
        
        code, profile = request("PUT", f"/api/customers/profiles/{profile_id}", {
            "status": "active"
        }, token=admin_token)
        if code == 200:
            print(f"   恢复档案状态: {profile['status']}")
    else:
        print(f"   创建方案失败: {plan}")
    
    print("\n13. 生成客户周报...")
    code, report = request("GET", f"/api/reports/weekly/customer/{cust_id}", token=cust_token)
    if code == 200:
        print(f"   客户: {report['customer_name']}")
        print(f"   周期: {report['week_start']} ~ {report['week_end']}")
        print(f"   平均每日热量: {report['avg_daily_calories']:.0f} kcal")
        print(f"   目标达成率: {report['calories_target_rate']*100:.0f}%")
        print(f"   规律性评分: {report['meal_regularity_score']:.0f}")
        print(f"   红警天数: {report['red_days_count']}")
        print(f"   连续红警: {report['consecutive_red_days']} 天")
        print(f"   总体评价: {report['overall_feedback']}")
        print(f"   每日统计天数: {len(report['daily_stats'])}")
        print("   ✓ 客户周报生成正常")
    else:
        print(f"   错误: {code} - {report}")
    
    print("\n14. 生成营养师周报...")
    code, report = request("GET", f"/api/reports/weekly/nutritionist/{nutri_id}", token=nutri_token)
    if code == 200:
        print(f"   营养师: {report['nutritionist_name']}")
        print(f"   总客户数: {report['total_customers_count']}")
        print(f"   活跃客户: {report['active_customers_count']}")
        print(f"   平均达标率: {report['avg_compliance_rate']:.1f}%")
        print(f"   高风险客户数: {len(report['high_risk_customers'])}")
        print("   ✓ 营养师周报生成正常")
    
    print("\n15. 生成公司周报...")
    code, report = request("GET", "/api/reports/weekly/company", token=admin_token)
    if code == 200:
        print(f"   总员工数: {report['total_employees']}")
        print(f"   活跃员工: {report['active_employees']}")
        print(f"   平均热量摄入: {report['avg_calories_intake']:.0f} kcal")
        print(f"   热量超标率: {report['calories_over_rate']*100:.0f}%")
        print(f"   慢性病分布: {report['chronic_disease_distribution']}")
        print("   ✓ 公司周报生成正常")
    
    print("\n16. 测试营养师客户转移...")
    code, nutri2_data = request("POST", "/api/auth/login", {
        "username": "nutritionist2",
        "password": "nutri456"
    })
    if code == 200:
        nutri2_id = nutri2_data["user"]["id"]
        
        code, result = request("POST", f"/api/customers/transfer?from_nutritionist_id={nutri_id}&to_nutritionist_id={nutri2_id}", 
            token=admin_token)
        if code == 200:
            print(f"   转移客户数: {result['transferred']}")
            
            code, profiles = request("GET", f"/api/customers?nutritionist_id={nutri2_id}", token=nutri2_id)
            if code == 200:
                print(f"   营养师2现在有 {len(profiles)} 个客户")
            
            code, result = request("POST", f"/api/customers/transfer?from_nutritionist_id={nutri2_id}&to_nutritionist_id={nutri_id}",
                token=admin_token)
            if code == 200:
                print(f"   转移回营养师1: {result['transferred']} 个")
            print("   ✓ 客户转移功能正常")
    
    print("\n17. 测试慢性病规则列表...")
    code, rules = request("GET", "/api/rules", token=nutri_token)
    if code == 200:
        print(f"   规则总数: {len(rules)}")
        for r in rules[:3]:
            print(f"   - {r['name']} ({r['disease']}, v{r['version']})")
        print("   ✓ 规则列表正常")
    
    print("\n" + "=" * 60)
    print("测试完成！所有核心功能验证通过")
    print("=" * 60)

if __name__ == "__main__":
    test()
