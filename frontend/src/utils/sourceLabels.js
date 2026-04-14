export const sourceLabelMap = {
  NTEK: '北测认证（NTEK）',
  SGS: 'SGS 认证新闻',
  UL: 'UL 认证合规新闻',
  CN_NMPA: '中国国家药监局（NMPA）',
  US_FDA: '美国 FDA',
  US_FDA_RECALL: '美国 FDA 召回记录',
  US_FDA_EVENT: '美国 FDA 事件报告',
  US_FDA_REGISTRATION: '美国 FDA 注册数据',
  US_FDA_GUIDANCE: '美国 FDA 指导文档',
  US_FDA_510K: '美国 FDA 510(k) 申请',
  US_CBP: '美国 CBP 简报',
  US_CBP_RULINGS: '美国 CBP 裁决',
  EU_MDCG_GUIDANCE: '欧盟 MDCG 指导文档',
  EU_EBTI_CUSTOMS: '欧盟 EBTI',
  EU_CUSTOMS_CLASS: '欧盟海关（CLASS）',
  EU_EUDAMED: '欧盟 EUDAMED',
  EU_EUDAMED_MANUFACTURERS: '欧盟 Manufacturers',
  JP_PMDA_RECALL: '日本 PMDA 召回记录',
  JP_PMDA_REGISTRATION: '日本 PMDA 注册数据',
  JP_PMDA_GUIDANCE: '日本 PMDA 指导文档',
  KR_MFDS_RECALL: '韩国 MFDS 召回记录',
  KR_MFDS_REGISTRATION: '韩国 MFDS 注册数据',
  KR_MFDS_GUIDANCE: '韩国 MFDS 指导文档',
  KR_CUSTOMS_CASE: '韩国海关案例',
  TW_TFDA_RECALL: '台湾 TFDA 召回记录',
  TW_TFDA_EVENT: '台湾 TFDA 事件报告',
  TW_TFDA_REGISTRATION: '台湾 TFDA 注册数据',
  TW_TFDA_GUIDANCE: '台湾 TFDA 指导文档',
  TW_CUSTOMS_CASE: '台湾海关案例'
}

export const formatSourceLabel = (source) => {
  const normalized = String(source || '').trim()
  if (!normalized) return '未命名来源'
  return sourceLabelMap[normalized] || normalized
}
