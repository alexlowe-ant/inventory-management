<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <!-- Budget card -->
      <div class="card budget-card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budget') }}</h3>
        </div>
        <div class="budget-body">
          <div class="budget-display">{{ formatCurrency(budget, currentCurrency) }}</div>
          <div class="budget-controls">
            <input
              type="range"
              class="budget-slider"
              :min="BUDGET_MIN"
              :max="BUDGET_MAX"
              :step="BUDGET_STEP"
              v-model.number="budget"
              :aria-label="t('restocking.budget')"
            />
            <input
              type="number"
              class="budget-input"
              :min="BUDGET_MIN"
              :max="BUDGET_MAX"
              :step="BUDGET_STEP"
              :value="budget"
              @input="onBudgetInput"
              :aria-label="t('restocking.budget')"
            />
          </div>
          <p class="budget-hint">{{ t('restocking.budgetHint') }}</p>
        </div>
      </div>

      <!-- Summary stats -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.plannedSpend') }}</div>
          <div class="stat-value">{{ formatCurrency(plannedSpend, currentCurrency) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatCurrency(remainingBudget, currentCurrency) }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budgetUsed') }}</div>
          <div class="stat-value">{{ budgetUsedPercent }}%</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.recommendations') }}</div>
          <div class="stat-value">{{ t('restocking.itemsSelected', { count: recommendations.length }) }}</div>
        </div>
      </div>

      <!-- Order result banners -->
      <div v-if="orderResult" class="banner banner-success">
        <span>{{ t('restocking.orderPlaced', { number: orderResult.order_number, days: orderResult.lead_time_days }) }}</span>
        <router-link to="/orders" class="banner-link">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="orderError" class="banner banner-error">
        {{ t('restocking.orderFailed') }}: {{ orderError }}
      </div>

      <!-- Recommendations table -->
      <div class="card">
        <div class="card-header rec-header">
          <div>
            <h3 class="card-title">{{ t('restocking.recommendations') }}</h3>
            <p class="card-hint">{{ t('restocking.recommendationsHint') }}</p>
          </div>
          <button
            class="btn-primary"
            :disabled="recommendations.length === 0 || submitting || alreadyOrdered"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="recommendations.length === 0" class="empty-state">
          {{ itemsWithGap.length === 0 ? t('restocking.allStocked') : t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container">
          <table class="rec-table">
            <thead>
              <tr>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th class="num">{{ t('restocking.table.stock') }}</th>
                <th class="num">{{ t('restocking.table.forecast') }}</th>
                <th class="num">{{ t('restocking.table.gap') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
                <th>{{ t('restocking.table.coverage') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="rec in recommendations" :key="rec.item_sku">
                <td>{{ translateProductName(rec.item_name) }}</td>
                <td><strong>{{ rec.item_sku }}</strong></td>
                <td>
                  <span :class="['badge', rec.trend]">{{ t(`trends.${rec.trend}`) }}</span>
                </td>
                <td class="num">{{ rec.stock_on_hand }}</td>
                <td class="num">{{ rec.forecasted_demand }}</td>
                <td class="num">{{ rec.gap }}</td>
                <td class="num">{{ formatCurrencyWithDecimals(rec.unit_cost, currentCurrency, 2) }}</td>
                <td class="num"><strong>{{ rec.quantity }}</strong></td>
                <td class="num">{{ formatCurrencyWithDecimals(rec.line_total, currentCurrency, 2) }}</td>
                <td>{{ t('orders.submitted.leadTimeDays', { days: rec.lead_time_days }) }}</td>
                <td>
                  <div class="coverage">
                    <div class="coverage-bar">
                      <div class="coverage-fill" :style="{ width: Math.min(100, rec.coverage * 100) + '%' }"></div>
                    </div>
                    <span class="coverage-pct">{{ Math.round(rec.coverage * 100) }}%</span>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Items with a gap that did not fit the budget -->
      <div v-if="unaffordable.length > 0" class="card muted-card">
        <div class="card-header">
          <div>
            <h3 class="card-title">{{ t('restocking.notRecommended') }} ({{ unaffordable.length }})</h3>
            <p class="card-hint">{{ t('restocking.notRecommendedHint') }}</p>
          </div>
        </div>
        <ul class="unaffordable-list">
          <li v-for="item in unaffordable" :key="item.item_sku" class="unaffordable-item">
            <span class="unaffordable-name">{{ translateProductName(item.item_name) }}</span>
            <span class="unaffordable-meta">
              {{ item.item_sku }} &middot; {{ t('restocking.table.gap') }} {{ item.gap }} &middot; {{ formatCurrencyWithDecimals(item.unit_cost, currentCurrency, 2) }}
            </span>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const BUDGET_MIN = 0
const BUDGET_MAX = 250000
const BUDGET_STEP = 1000
const TREND_WEIGHT = { increasing: 1.5, stable: 1.0, decreasing: 0.5 }

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const forecasts = ref([])
    const budget = ref(50000)

    const submitting = ref(false)
    const orderResult = ref(null)
    // Budget the last successful order was placed at. Stock levels are not
    // updated after ordering, so without this guard a second click would submit
    // an identical duplicate order. Changing the budget re-enables the button.
    const orderedAtBudget = ref(null)
    const alreadyOrdered = computed(() => orderedAtBudget.value === budget.value)
    const orderError = ref(null)

    // Clamp typed budget values so the slider and number input stay in sync
    const onBudgetInput = (event) => {
      const value = Number(event.target.value)
      if (Number.isNaN(value)) return
      budget.value = Math.min(BUDGET_MAX, Math.max(BUDGET_MIN, value))
    }

    // Items with a positive demand gap, ranked by priority score.
    // score = (gap / forecast) * trendWeight, so items that are further from
    // covering forecasted demand and trending up come first.
    const itemsWithGap = computed(() => {
      return forecasts.value
        .filter(f => f.unit_cost != null && f.unit_cost > 0 && f.forecasted_demand > 0)
        .map(f => ({ ...f, gap: Math.max(0, f.forecasted_demand - (f.stock_on_hand || 0)) }))
        .filter(f => f.gap > 0)
        .map(f => ({
          ...f,
          score: (f.gap / f.forecasted_demand) * (TREND_WEIGHT[f.trend] ?? 1.0)
        }))
        .sort((a, b) => b.score - a.score || b.gap - a.gap)
    })

    // Greedy fill: walk the ranked list and buy as much of each gap as the
    // remaining budget allows. We keep going after an item gets 0 units because
    // a cheaper item further down may still fit.
    const allocation = computed(() => {
      let remaining = budget.value
      const picked = []
      const skipped = []
      for (const item of itemsWithGap.value) {
        const qty = Math.min(item.gap, Math.floor(remaining / item.unit_cost))
        if (qty > 0) {
          const lineTotal = qty * item.unit_cost
          picked.push({
            ...item,
            quantity: qty,
            line_total: lineTotal,
            coverage: ((item.stock_on_hand || 0) + qty) / item.forecasted_demand
          })
          remaining -= lineTotal
        } else {
          skipped.push(item)
        }
      }
      return { picked, skipped }
    })

    const recommendations = computed(() => allocation.value.picked)
    const unaffordable = computed(() => allocation.value.skipped)

    const plannedSpend = computed(() =>
      recommendations.value.reduce((sum, r) => sum + r.line_total, 0)
    )
    const remainingBudget = computed(() => Math.max(0, budget.value - plannedSpend.value))
    const budgetUsedPercent = computed(() =>
      budget.value > 0 ? Math.round((plannedSpend.value / budget.value) * 100) : 0
    )

    const loadForecasts = async () => {
      try {
        loading.value = true
        error.value = null
        forecasts.value = await api.getDemandForecasts()
      } catch (err) {
        error.value = 'Failed to load demand forecasts: ' + err.message
        console.error('Load error:', err)
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (recommendations.value.length === 0 || submitting.value) return
      submitting.value = true
      orderResult.value = null
      orderError.value = null
      try {
        const payload = {
          budget: budget.value,
          items: recommendations.value.map(r => ({
            sku: r.item_sku,
            name: r.item_name,
            quantity: r.quantity,
            unit_cost: r.unit_cost,
            lead_time_days: r.lead_time_days
          }))
        }
        orderResult.value = await api.createRestockOrder(payload)
        orderedAtBudget.value = budget.value
      } catch (err) {
        // Surface the server's validation detail when available (e.g. 422 over budget)
        orderError.value = err.response?.data?.detail || err.message
        console.error('Order error:', err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadForecasts)

    return {
      t,
      currentCurrency,
      translateProductName,
      formatCurrency,
      formatCurrencyWithDecimals,
      BUDGET_MIN,
      BUDGET_MAX,
      BUDGET_STEP,
      loading,
      error,
      budget,
      onBudgetInput,
      itemsWithGap,
      recommendations,
      unaffordable,
      plannedSpend,
      remainingBudget,
      budgetUsedPercent,
      submitting,
      orderResult,
      alreadyOrdered,
      orderError,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-card {
  margin-bottom: 2rem;
}

.budget-body {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.budget-display {
  font-size: 2.5rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.02em;
}

.budget-controls {
  display: flex;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
}

.budget-slider {
  flex: 1;
  min-width: 200px;
  accent-color: #0f172a;
  cursor: pointer;
}

.budget-input {
  width: 140px;
  padding: 0.5rem 0.75rem;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-size: 0.938rem;
  color: #0f172a;
  background: white;
}

.budget-input:focus {
  outline: none;
  border-color: #0f172a;
  box-shadow: 0 0 0 3px rgba(15, 23, 42, 0.1);
}

.budget-hint {
  font-size: 0.813rem;
  color: #64748b;
  margin: 0;
}

.rec-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
  flex-wrap: wrap;
}

.card-hint {
  font-size: 0.813rem;
  color: #64748b;
  margin: 0.25rem 0 0;
}

.btn-primary {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.625rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s ease;
  white-space: nowrap;
}

.btn-primary:hover:not(:disabled) {
  background: #1e293b;
}

.btn-primary:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
  font-size: 0.875rem;
}

.banner-success {
  background: #d1fae5;
  border: 1px solid #a7f3d0;
  color: #065f46;
}

.banner-error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
}

.banner-link {
  color: #065f46;
  font-weight: 600;
  text-decoration: underline;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
  font-size: 0.875rem;
}

.rec-table td.num,
.rec-table th.num {
  text-align: right;
  white-space: nowrap;
}

.coverage {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-width: 110px;
}

.coverage-bar {
  flex: 1;
  height: 6px;
  background: #e2e8f0;
  border-radius: 3px;
  overflow: hidden;
}

.coverage-fill {
  height: 100%;
  background: #0f172a;
  border-radius: 3px;
  transition: width 0.15s ease;
}

.coverage-pct {
  font-size: 0.75rem;
  color: #64748b;
  min-width: 36px;
  text-align: right;
}

.muted-card {
  margin-top: 1.5rem;
  background: #f8fafc;
}

.unaffordable-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.unaffordable-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  padding: 0.5rem 0.75rem;
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
}

.unaffordable-name {
  font-size: 0.875rem;
  color: #475569;
  font-weight: 500;
}

.unaffordable-meta {
  font-size: 0.813rem;
  color: #94a3b8;
}

@media (max-width: 640px) {
  .budget-display {
    font-size: 1.75rem;
  }

  .budget-input {
    width: 100%;
  }

  .btn-primary {
    width: 100%;
  }
}
</style>
