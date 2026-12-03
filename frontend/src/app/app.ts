import { Component, computed, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { ClaimAppeal } from './claim-appeal/claim-appeal';

import { ClaimReadiness } from './claim-readiness/claim-readiness';
import { Report } from './services/report';
import { PolicyComparison } from './policy-comparison/policy-comparison';
import { AiChatbot } from './ai-chatbot/ai-chatbot';

// =====================================================
// POLICY TYPES
// =====================================================

interface PolicyField {
  value: string | null;
  page: number | null;
}

interface PolicyInformation {
  insurance_company: PolicyField;
  policy_number: PolicyField;
  sum_insured: PolicyField;
  policy_start_date: PolicyField;
  policy_end_date: PolicyField;
  waiting_period: PolicyField;
  co_payment: PolicyField;
  room_rent_limit: PolicyField;
  exclusions: PolicyField;
}

interface AdditionalConditions {
  waiting_periods: PolicyField[];
  exclusions: PolicyField[];
}

interface PolicyAnalysisResponse {
  filename: string;
  is_insurance_document: boolean;
  message: string;
  policy_information: PolicyInformation | null;
  additional_conditions: AdditionalConditions | null;
}

interface PolicySource {
  page: number;
  text: string;
  score: number;
}

interface PolicyQuestionResponse {
  question: string;
  answer: string;
  sources: PolicySource[];
}

// =====================================================
// HOSPITAL BILL TYPES
// =====================================================

interface HospitalDetails {
  hospital_name: string | null;
  bill_number: string | null;
  admission_date: string | null;
  discharge_date: string | null;
}

interface HospitalExpense {
  description: string;
  category: string;
  amount: number;
  page: number;
  service_date: string | null;
  quantity: number | null;
  unit_rate: number | null;
  calculated_amount: number | null;
  amount_difference: number | null;
  warnings: string[];
}

interface MissingInformation {
  description: string;
  page: number;
  warnings: string[];
}

interface HospitalBillAnalysis {
  hospital_details?: HospitalDetails;
  expenses: HospitalExpense[];
  calculated_total: number;
  stated_total: number | null;
  stated_total_page: number | null;
  difference: number | null;
  potential_duplicates: HospitalExpense[];
  missing_information?: MissingInformation[];
  message: string;
}

interface HospitalBillResponse {
  filename: string;
  total_pages: number;
  analysis: HospitalBillAnalysis;
}

// =====================================================
// CLAIM TYPES
// =====================================================

interface ClaimField {
  value: string | number | null;
  page: number | null;
}

interface ClaimInformation {
  claim_number: ClaimField;
  policy_number: ClaimField;
  insurance_company: ClaimField;
  claim_status: ClaimField;
  claim_amount: ClaimField;
  approved_amount: ClaimField;
  deducted_amount: ClaimField;
  rejection_reason: ClaimField;
  decision_date: ClaimField;
}

interface ClaimFinancialSummary {
  claimed_amount: number | null;
  approved_amount: number | null;
  stated_deduction: number | null;
  calculated_difference: number | null;
  deduction_breakdown_total: number | null;
  reconciliation_difference: number | null;
  breakdown_difference: number | null;
}

interface ClaimDeduction {
  reason: string;
  amount: number;
  page: number;
}

interface RequestedDocument {
  document: string;
  page: number;
}

interface ClaimAnalysis {
  claim_information: ClaimInformation;
  normalized_claim_status: string;
  financial_summary: ClaimFinancialSummary;
  deductions: ClaimDeduction[];
  requested_documents: RequestedDocument[];
  warnings: string[];
  clarification_questions: string[];
  message: string;
}

interface ClaimAnalysisResponse {
  filename: string;
  total_pages: number;
  analysis: ClaimAnalysis;
}

// =====================================================
// COMBINED CLAIM TYPES
// =====================================================

interface CombinedSource {
  document: string;
  page: number;
  field?: string;
}

interface CombinedCheck {
  check: string;
  status: 'matched' | 'review' | 'not_verified';
  message: string;
  sources: CombinedSource[];
}

interface CombinedSummary {
  hospital_bill_total: number | null;
  claimed_amount: number | null;
  approved_amount: number | null;
  deducted_amount: number | null;
  claim_status: string;
}

interface CombinedPolicyReview {
  deduction_related_findings: CombinedCheck[];
  waiting_periods_for_review: PolicyField[];
  exclusions_for_review: PolicyField[];
}

interface CombinedRequestedDocument {
  document: string;
  page: number;
  status: string;
  message: string;
}

interface CombinedReview {
  summary: CombinedSummary;
  document_checks: CombinedCheck[];
  policy_review: CombinedPolicyReview;
  requested_documents: CombinedRequestedDocument[];
  policy_identity_verified: boolean;
  review_items_count: number;
  not_verified_items_count: number;
  message: string;
  disclaimer: string;
}

interface CombinedClaimResponse {
  documents: {
    policy: string;
    hospital_bill: string;
    claim_letter: string;
  };
  combined_review: CombinedReview;
}

// =====================================================
// MAIN COMPONENT
// =====================================================

@Component({
  selector: 'app-root',
  imports: [
  ClaimReadiness,
  ClaimAppeal,
  PolicyComparison,
  AiChatbot
],
  templateUrl: './app.html',
  styleUrl: './app.scss'
})
export class App {

  readonly Math = Math;

  private readonly http = inject(HttpClient);
  private readonly reportService = inject(Report);

  backendStatus = signal('Checking backend...');

  // Policy
  selectedFile = signal<File | null>(null);
  isUploading = signal(false);
  uploadMessage = signal('');
  policyData = signal<PolicyInformation | null>(null);
  additionalConditions = signal<AdditionalConditions | null>(null);

  // Policy Q&A
  question = signal('');
  isAsking = signal(false);
  questionResponse = signal<PolicyQuestionResponse | null>(null);
  questionError = signal('');

  // Hospital bill
  selectedBillFile = signal<File | null>(null);
  isAnalyzingBill = signal(false);
  billMessage = signal('');
  billData = signal<HospitalBillAnalysis | null>(null);

  isDownloadingBillReport = signal(false);
  billReportError = signal('');

  // Insurance claim
  selectedClaimFile = signal<File | null>(null);
  isAnalyzingClaim = signal(false);
  claimMessage = signal('');
  claimData = signal<ClaimAnalysis | null>(null);

  isDownloadingClaimReport = signal(false);
  claimReportError = signal('');

  // Combined claim
  combinedPolicyFile = signal<File | null>(null);
  combinedBillFile = signal<File | null>(null);
  combinedClaimFile = signal<File | null>(null);

  isAnalyzingCombined = signal(false);
  combinedMessage = signal('');
  combinedData = signal<CombinedReview | null>(null);

  combinedDocuments = signal<
    CombinedClaimResponse['documents'] | null
  >(null);

  // NEW: Combined Claim PDF Download
  isDownloadingCombinedReport = signal(false);
  combinedReportError = signal('');

  // =====================================================
  // COMPUTED FIELDS
  // =====================================================

  policyFields = computed(() => {
    const policy = this.policyData();

    if (!policy) {
      return [];
    }

    return [
      { label: 'Insurance Company', data: policy.insurance_company },
      { label: 'Policy Number', data: policy.policy_number },
      { label: 'Sum Insured', data: policy.sum_insured },
      { label: 'Policy Start Date', data: policy.policy_start_date },
      { label: 'Policy End Date', data: policy.policy_end_date },
      { label: 'Co-payment', data: policy.co_payment },
      { label: 'Room Accommodation', data: policy.room_rent_limit }
    ];
  });

  claimFields = computed(() => {
    const claim = this.claimData();

    if (!claim) {
      return [];
    }

    const info = claim.claim_information;

    return [
      { label: 'Claim Number', data: info.claim_number },
      { label: 'Policy Number', data: info.policy_number },
      { label: 'Insurance Company', data: info.insurance_company },
      { label: 'Claim Status', data: info.claim_status },
      { label: 'Decision Date', data: info.decision_date }
    ];
  });

  combinedMatchedCount = computed(() => {
    return this.combinedData()?.document_checks.filter(
      check => check.status === 'matched'
    ).length ?? 0;
  });

  combinedChecks = computed(() => {
    const review = this.combinedData();

    if (!review) {
      return [];
    }

    return [
      ...review.document_checks,
      ...review.policy_review.deduction_related_findings
    ];
  });

  // =====================================================
  // INITIALIZATION
  // =====================================================

  constructor() {
    this.checkBackendHealth();
  }

  checkBackendHealth(): void {
    this.http.get<{ status: string }>(
      'http://localhost:8000/health'
    ).subscribe({
      next: response => {
        this.backendStatus.set(response.status);
      },
      error: () => {
        this.backendStatus.set('Backend connection failed');
      }
    });
  }

  // =====================================================
  // SHARED HELPERS
  // =====================================================

  private isValidPdf(file: File): boolean {
    return (
      file.name.toLowerCase().endsWith('.pdf') &&
      (!file.type || file.type === 'application/pdf') &&
      file.size > 0 &&
      file.size <= 10 * 1024 * 1024
    );
  }

  private getErrorMessage(
    error: any,
    fallback: string
  ): string {
    return typeof error.error?.detail === 'string'
      ? error.error.detail
      : fallback;
  }

  displayValue(
    value: string | number | null | undefined
  ): string {
    if (
      value === null ||
      value === undefined ||
      value === ''
    ) {
      return 'Not provided';
    }

    return String(value);
  }

  formatCurrency(
    amount: number | null | undefined
  ): string {
    if (amount === null || amount === undefined) {
      return 'Not available';
    }

    return new Intl.NumberFormat('en-IN', {
      style: 'currency',
      currency: 'INR',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(amount);
  }

  // =====================================================
  // POLICY ANALYZER
  // =====================================================

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];

    this.selectedFile.set(null);
    this.policyData.set(null);
    this.additionalConditions.set(null);
    this.uploadMessage.set('');

    this.question.set('');
    this.questionResponse.set(null);
    this.questionError.set('');

    if (!file) {
      return;
    }

    if (!this.isValidPdf(file)) {
      this.uploadMessage.set(
        'Please select a valid PDF under 10 MB.'
      );
      return;
    }

    this.selectedFile.set(file);
  }

  analyzePolicy(): void {
    const file = this.selectedFile();

    if (!file || this.isUploading() || this.isAsking()) {
      return;
    }

    const formData = new FormData();
    formData.append('file', file);

    this.isUploading.set(true);
    this.policyData.set(null);
    this.additionalConditions.set(null);
    this.questionResponse.set(null);
    this.questionError.set('');
    this.uploadMessage.set('Analyzing insurance policy...');

    this.http.post<PolicyAnalysisResponse>(
      'http://localhost:8000/analyze-policy',
      formData
    ).subscribe({
      next: response => {
        if (
          response.is_insurance_document &&
          response.policy_information
        ) {
          this.policyData.set(response.policy_information);

          this.additionalConditions.set(
            response.additional_conditions ?? null
          );

          this.uploadMessage.set(
            'Policy information extracted. Verify the original document.'
          );
        } else {
          this.uploadMessage.set(response.message);
        }

        this.isUploading.set(false);
      },
      error: error => {
        this.uploadMessage.set(
          this.getErrorMessage(error, 'Unable to analyze policy.')
        );
        this.isUploading.set(false);
      }
    });
  }

  getWaitingPeriods(): PolicyField[] {
    const conditions = this.additionalConditions();

    if (conditions?.waiting_periods?.length) {
      return conditions.waiting_periods;
    }

    const fallback = this.policyData()?.waiting_period;
    return fallback?.value ? [fallback] : [];
  }

  getExclusions(): PolicyField[] {
    const conditions = this.additionalConditions();

    if (conditions?.exclusions?.length) {
      return conditions.exclusions;
    }

    const fallback = this.policyData()?.exclusions;
    return fallback?.value ? [fallback] : [];
  }

  // =====================================================
  // POLICY Q&A
  // =====================================================

  onQuestionChanged(event: Event): void {
    const input = event.target as HTMLTextAreaElement;
    this.question.set(input.value);
  }

  askPolicy(): void {
    const file = this.selectedFile();
    const currentQuestion = this.question().trim();

    if (
      !file ||
      !this.policyData() ||
      !currentQuestion ||
      currentQuestion.length > 500 ||
      this.isAsking() ||
      this.isUploading()
    ) {
      return;
    }

    const formData = new FormData();
    formData.append('file', file);
    formData.append('question', currentQuestion);

    this.isAsking.set(true);
    this.questionResponse.set(null);
    this.questionError.set('');

    this.http.post<PolicyQuestionResponse>(
      'http://localhost:8000/ask-policy',
      formData
    ).subscribe({
      next: response => {
        this.questionResponse.set(response);
        this.isAsking.set(false);
      },
      error: error => {
        this.questionError.set(
          this.getErrorMessage(
            error,
            'Unable to retrieve policy information.'
          )
        );
        this.isAsking.set(false);
      }
    });
  }

  // =====================================================
  // HOSPITAL BILL ANALYZER
  // =====================================================

  onBillFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];

    this.selectedBillFile.set(null);
    this.billData.set(null);
    this.billMessage.set('');
    this.billReportError.set('');

    if (!file) {
      return;
    }

    if (!this.isValidPdf(file)) {
      this.billMessage.set('Please select a valid PDF under 10 MB.');
      return;
    }

    this.selectedBillFile.set(file);
  }

  analyzeHospitalBill(): void {
    const file = this.selectedBillFile();

    if (!file || this.isAnalyzingBill()) {
      return;
    }

    const formData = new FormData();
    formData.append('file', file);

    this.isAnalyzingBill.set(true);
    this.billData.set(null);
    this.billReportError.set('');
    this.billMessage.set('Analyzing hospital bill...');

    this.http.post<HospitalBillResponse>(
      'http://localhost:8000/hospital-bill/analyze',
      formData
    ).subscribe({
      next: response => {
        this.billData.set(response.analysis);
        this.billMessage.set(
          'Hospital bill processed. Review the analysis below.'
        );
        this.isAnalyzingBill.set(false);
      },
      error: error => {
        this.billMessage.set(
          this.getErrorMessage(
            error,
            'Unable to analyze hospital bill.'
          )
        );
        this.isAnalyzingBill.set(false);
      }
    });
  }

  downloadHospitalBillReport(): void {
    const analysis = this.billData();

    if (
      !analysis ||
      this.isDownloadingBillReport() ||
      this.isAnalyzingBill()
    ) {
      return;
    }

    this.isDownloadingBillReport.set(true);
    this.billReportError.set('');

    this.reportService.downloadReport(
      'hospital_bill',
      { ...analysis }
    ).subscribe({
      next: () => {
        this.isDownloadingBillReport.set(false);
      },
      error: () => {
        this.billReportError.set(
          'Unable to download the hospital bill PDF report.'
        );
        this.isDownloadingBillReport.set(false);
      }
    });
  }

  // =====================================================
  // HOSPITAL BILL HELPERS
  // =====================================================

  private getExpenseKey(expense: HospitalExpense): string {
    return JSON.stringify([
      expense.description.trim().toLowerCase(),
      expense.service_date ?? null,
      expense.quantity ?? null,
      expense.unit_rate ?? null,
      expense.amount
    ]);
  }

  isPotentialDuplicate(expense: HospitalExpense): boolean {
    const bill = this.billData();

    if (!bill) {
      return false;
    }

    const key = this.getExpenseKey(expense);

    const duplicateExists = bill.potential_duplicates.some(
      item => this.getExpenseKey(item) === key
    );

    return duplicateExists && bill.expenses.filter(
      item => this.getExpenseKey(item) === key
    ).length > 1;
  }

  hasArithmeticMismatch(expense: HospitalExpense): boolean {
    return (
      expense.amount_difference !== null &&
      Math.abs(expense.amount_difference) > 0.01
    );
  }

  needsReview(expense: HospitalExpense): boolean {
    return (
      this.isPotentialDuplicate(expense) ||
      this.hasArithmeticMismatch(expense) ||
      expense.warnings.length > 0
    );
  }

  getExpenseStatus(expense: HospitalExpense): string {
    if (this.hasArithmeticMismatch(expense)) {
      return 'Amount mismatch';
    }

    if (this.isPotentialDuplicate(expense)) {
      return 'Possible duplicate';
    }

    if (expense.warnings.length > 0) {
      return 'Missing details';
    }

    return 'No issue detected';
  }

  getArithmeticMismatchCount(): number {
    return this.billData()?.expenses.filter(
      expense => this.hasArithmeticMismatch(expense)
    ).length ?? 0;
  }

  getMissingInformationCount(): number {
    return this.billData()?.missing_information?.length ?? 0;
  }

  getHospitalDetails(): HospitalDetails {
    return this.billData()?.hospital_details ?? {
      hospital_name: null,
      bill_number: null,
      admission_date: null,
      discharge_date: null
    };
  }

  // =====================================================
  // INSURANCE CLAIM ANALYZER
  // =====================================================

  onClaimFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];

    this.selectedClaimFile.set(null);
    this.claimData.set(null);
    this.claimMessage.set('');
    this.claimReportError.set('');

    if (!file) {
      return;
    }

    if (!this.isValidPdf(file)) {
      this.claimMessage.set('Please select a valid PDF under 10 MB.');
      return;
    }

    this.selectedClaimFile.set(file);
  }

  analyzeClaim(): void {
    const file = this.selectedClaimFile();

    if (!file || this.isAnalyzingClaim()) {
      return;
    }

    const formData = new FormData();
    formData.append('file', file);

    this.isAnalyzingClaim.set(true);
    this.claimData.set(null);
    this.claimReportError.set('');
    this.claimMessage.set('Analyzing insurance claim...');

    this.http.post<ClaimAnalysisResponse>(
      'http://localhost:8000/claim/analyze',
      formData
    ).subscribe({
      next: response => {
        this.claimData.set(response.analysis);
        this.claimMessage.set(
          'Claim document analyzed. Review the findings below.'
        );
        this.isAnalyzingClaim.set(false);
      },
      error: error => {
        this.claimMessage.set(
          this.getErrorMessage(
            error,
            'Unable to analyze claim document.'
          )
        );
        this.isAnalyzingClaim.set(false);
      }
    });
  }

  downloadInsuranceClaimReport(): void {
    const analysis = this.claimData();

    if (
      !analysis ||
      this.isDownloadingClaimReport() ||
      this.isAnalyzingClaim()
    ) {
      return;
    }

    this.isDownloadingClaimReport.set(true);
    this.claimReportError.set('');

    this.reportService.downloadReport(
      'claim',
      { ...analysis }
    ).subscribe({
      next: () => {
        this.isDownloadingClaimReport.set(false);
      },
      error: () => {
        this.claimReportError.set(
          'Unable to download the insurance claim PDF report.'
        );
        this.isDownloadingClaimReport.set(false);
      }
    });
  }

  hasClaimReconciliationIssue(): boolean {
    const summary = this.claimData()?.financial_summary;

    if (!summary) {
      return false;
    }

    return (
      (
        summary.reconciliation_difference !== null &&
        Math.abs(summary.reconciliation_difference) > 0.01
      ) ||
      (
        summary.breakdown_difference !== null &&
        Math.abs(summary.breakdown_difference) > 0.01
      )
    );
  }

  getClaimStatusLabel(): string {
    const status = this.claimData()?.normalized_claim_status;

    switch (status) {
      case 'approved':
        return 'Approved';
      case 'partially_approved':
        return 'Partially Approved';
      case 'rejected':
        return 'Rejected';
      case 'pending':
        return 'Pending';
      default:
        return 'Unknown';
    }
  }

  // =====================================================
  // COMBINED CLAIM REVIEW
  // =====================================================

  onCombinedFileSelected(
    event: Event,
    type: 'policy' | 'bill' | 'claim'
  ): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0] ?? null;

    this.combinedData.set(null);
    this.combinedDocuments.set(null);
    this.combinedMessage.set('');
    this.combinedReportError.set('');

    let selected: File | null = file;

    if (file && !this.isValidPdf(file)) {
      selected = null;
      input.value = '';

      this.combinedMessage.set(
        'Please select a valid PDF file under 10 MB.'
      );
    }

    switch (type) {
      case 'policy':
        this.combinedPolicyFile.set(selected);
        break;

      case 'bill':
        this.combinedBillFile.set(selected);
        break;

      case 'claim':
        this.combinedClaimFile.set(selected);
        break;
    }
  }

  canAnalyzeCombined(): boolean {
    return (
      this.combinedPolicyFile() !== null &&
      this.combinedBillFile() !== null &&
      this.combinedClaimFile() !== null &&
      !this.isAnalyzingCombined()
    );
  }

  analyzeCombinedClaim(): void {
    const policy = this.combinedPolicyFile();
    const bill = this.combinedBillFile();
    const claim = this.combinedClaimFile();

    if (
      !policy ||
      !bill ||
      !claim ||
      this.isAnalyzingCombined()
    ) {
      return;
    }

    const formData = new FormData();

    formData.append('policy_file', policy);
    formData.append('hospital_bill_file', bill);
    formData.append('claim_file', claim);

    this.isAnalyzingCombined.set(true);
    this.combinedData.set(null);
    this.combinedDocuments.set(null);
    this.combinedReportError.set('');
    this.combinedMessage.set('Reviewing all three documents...');

    this.http.post<CombinedClaimResponse>(
      'http://localhost:8000/combined-claim/analyze',
      formData
    ).subscribe({
      next: response => {
        this.combinedData.set(response.combined_review);
        this.combinedDocuments.set(response.documents);

        this.combinedMessage.set(
          'Combined review completed. Verify the findings against the original documents.'
        );

        this.isAnalyzingCombined.set(false);
      },
      error: error => {
        this.combinedMessage.set(
          this.getErrorMessage(
            error,
            'Unable to complete the combined claim review.'
          )
        );

        this.isAnalyzingCombined.set(false);
      }
    });
  }

  // =====================================================
  // NEW: COMBINED CLAIM PDF DOWNLOAD
  // =====================================================

  downloadCombinedClaimReport(): void {
    const analysis = this.combinedData();

    if (
      !analysis ||
      this.isDownloadingCombinedReport() ||
      this.isAnalyzingCombined()
    ) {
      return;
    }

    this.isDownloadingCombinedReport.set(true);
    this.combinedReportError.set('');

    this.reportService.downloadReport(
      'combined_claim',
      { ...analysis }
    ).subscribe({
      next: () => {
        this.isDownloadingCombinedReport.set(false);
      },
      error: () => {
        this.combinedReportError.set(
          'Unable to download the Combined Claim Review PDF.'
        );
        this.isDownloadingCombinedReport.set(false);
      }
    });
  }

  // =====================================================
  // COMBINED CLAIM HELPERS
  // =====================================================

  getCombinedStatusLabel(status: string): string {
    switch (status) {
      case 'matched':
        return 'Matched';
      case 'review':
        return 'Review Required';
      case 'not_verified':
        return 'Not Verified';
      default:
        return 'Unknown';
    }
  }

  getCombinedDocumentLabel(document: string): string {
    switch (document) {
      case 'policy':
        return 'Insurance Policy';
      case 'hospital_bill':
        return 'Hospital Bill';
      case 'claim_letter':
        return 'Claim Letter';
      default:
        return document;
    }
  }

  getCombinedClaimStatus(): string {
    const status = this.combinedData()?.summary.claim_status;

    switch (status) {
      case 'partially_approved':
        return 'Partially Approved';
      case 'approved':
        return 'Approved';
      case 'rejected':
        return 'Rejected';
      case 'pending':
        return 'Pending';
      default:
        return 'Unknown';
    }
  }
}